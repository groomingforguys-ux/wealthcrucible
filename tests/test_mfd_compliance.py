"""Tests for Sikka Mutual Funds DPDP Act 2023 & AMFI 8-year compliance endpoints."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.app import app
from src.db.models import Base, CRMLead, MfdConsentAudit, MfdDeletionRequest


def _make_sqlite_session_scope():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    @contextmanager
    def _scope():
        session = SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    return _scope, SessionLocal


def test_consent_audit_and_erasure_with_db() -> None:
    scope, SessionLocal = _make_sqlite_session_scope()
    client = TestClient(app)

    # Seed a CRM lead to confirm non-statutory PII purge while preserving consent audit
    with scope() as s:
        s.add(
            CRMLead(
                lead_id="WL-TEST1",
                full_name="Meera Patel",
                email="meera@example.com",
                phone="9876543210",
                city="Mumbai",
                pipeline_stage="WAITLIST",
                notes="Interested in moderate basket",
                call_logs=[{"note": "initial call"}],
                source="WAITLIST_WEB",
                contact_consent=True,
            )
        )

    with patch("src.api.mfd_compliance_routes.session_scope", scope):
        r1 = client.post(
            "/api/v1/mfd/consent-audit",
            json={
                "email": "MEERA@example.com",
                "name": "Meera Patel",
                "consent_type": "terms_privacy_suitability",
                "policy_version": "2026-12",
                "granted": True,
                "basket_id": "moderate",
                "risk_score": 58,
                "suitability_answers": {"horizon": "5to7"},
            },
        )
        assert r1.status_code == 200
        b1 = r1.json()
        assert b1["status"] == "recorded"
        assert b1["policy_version"] == "2026-12"
        assert b1["storage"] == "postgres"
        assert b1["audit_id"].startswith("CONS-")

        # Idempotent retry
        r2 = client.post(
            "/api/v1/mfd/consent-audit",
            json={
                "email": "meera@example.com",
                "name": "Meera Patel",
                "consent_type": "terms_privacy_suitability",
                "policy_version": "2026-12",
                "granted": True,
                "basket_id": "moderate",
                "risk_score": 58,
                "suitability_answers": {"horizon": "5to7"},
            },
        )
        assert r2.status_code == 200
        b2 = r2.json()
        assert b2["status"] == "duplicate"
        assert b2["audit_id"] == b1["audit_id"]

        # Erasure request
        d1 = client.post(
            "/api/v1/mfd/delete-account",
            json={"email": "meera@example.com", "reason": "Closing account"},
        )
        assert d1.status_code == 200
        db1 = d1.json()
        assert db1["status"] == "scheduled"
        assert db1["request_id"].startswith("DEL-")
        assert db1["statutory_records_preserved"] is True

        # Idempotent erasure retry returns same request_id
        d2 = client.post(
            "/api/v1/mfd/delete-account",
            json={"email": "MEERA@example.com"},
        )
        assert d2.status_code == 200
        assert d2.json()["request_id"] == db1["request_id"]

    # Verify DB state: non-statutory lead purged, statutory consent audit intact
    with SessionLocal() as s:
        lead = s.query(CRMLead).filter_by(lead_id="WL-TEST1").first()
        assert lead is not None
        assert lead.full_name == "Deleted User"
        assert lead.phone is None
        assert lead.contact_consent is False
        assert lead.pipeline_stage == "ERASURE_SCHEDULED"

        audits = s.query(MfdConsentAudit).filter_by(email="meera@example.com").all()
        assert len(audits) == 1
        assert audits[0].audit_id == b1["audit_id"]

        deletions = s.query(MfdDeletionRequest).filter_by(email="meera@example.com").all()
        assert len(deletions) == 1
        assert deletions[0].request_id == db1["request_id"]


def test_consent_audit_and_erasure_jsonl_fallback(tmp_path: Path) -> None:
    audit_file = tmp_path / "consent_audit.jsonl"
    del_file = tmp_path / "deletion_requests.jsonl"
    client = TestClient(app)

    with (
        patch("src.api.mfd_compliance_routes.CONSENT_AUDIT_JSONL_PATH", audit_file),
        patch("src.api.mfd_compliance_routes.DELETION_REQUEST_JSONL_PATH", del_file),
        patch("src.api.mfd_compliance_routes.session_scope", side_effect=RuntimeError("db down")),
    ):
        r = client.post(
            "/api/v1/mfd/consent-audit",
            json={
                "email": "fallback@example.com",
                "consent_type": "cas_parse",
                "policy_version": "2026-12",
                "granted": True,
            },
        )
        assert r.status_code == 200
        assert r.json()["storage"] == "jsonl"
        assert audit_file.exists()

        d = client.post(
            "/api/v1/mfd/delete-account",
            json={"email": "fallback@example.com"},
        )
        assert d.status_code == 200
        assert d.json()["status"] == "scheduled"
        assert d.json()["storage"] == "jsonl"
        assert del_file.exists()


def test_push_token_and_profile_sync_with_db() -> None:
    scope, _SessionLocal = _make_sqlite_session_scope()
    client = TestClient(app)

    with patch("src.api.mfd_compliance_routes.session_scope", scope):
        # Not found before creation
        missing = client.get("/api/v1/mfd/profile?email=newuser@example.com")
        assert missing.status_code == 200
        assert missing.json() == {"found": False}

        # Upsert push token twice
        t1 = client.post(
            "/api/v1/mfd/push-token",
            json={
                "email": "user@example.com",
                "expo_push_token": "ExponentPushToken[abc123]",
                "platform": "ios",
            },
        )
        assert t1.status_code == 200
        assert t1.json() == {"status": "saved", "platform": "ios"}

        t2 = client.post(
            "/api/v1/mfd/push-token",
            json={
                "email": "USER@example.com",
                "expo_push_token": "ExponentPushToken[abc123]",
                "platform": "ios",
            },
        )
        assert t2.status_code == 200
        assert t2.json() == {"status": "saved", "platform": "ios"}

        # Save profile
        p1 = client.post(
            "/api/v1/mfd/profile",
            json={
                "email": "USER@example.com",
                "name": "Priya Nair",
                "phone": "9876543210",
                "basket_id": "moderate",
                "risk_score": 56,
                "horizon_label": "5 – 7 years",
                "sip_inr": 25000,
                "lumpsum_inr": 100000,
                "goals": ["Grow wealth over the long run"],
            },
        )
        assert p1.status_code == 200
        assert p1.json() == {
            "status": "saved",
            "email": "user@example.com",
            "basket_id": "moderate",
        }

        # Fetch profile back (cross-device restore)
        g = client.get("/api/v1/mfd/profile?email=user@example.com")
        assert g.status_code == 200
        body = g.json()
        assert body["found"] is True
        assert body["profile"]["basket_id"] == "moderate"
        assert body["profile"]["risk_score"] == 56
        assert body["profile"]["sip_inr"] == 25000
        assert body["profile"]["goals"] == ["Grow wealth over the long run"]
