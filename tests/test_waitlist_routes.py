"""Phase 3 tests: Pre-launch waitlist signup + JSONL fallback + ops waitlist."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.api.app import app
from src.api.ops_auth import ops_staff_dep
from src.db.models import OpsStaff


def _jsonl_signup(client: TestClient, payload: dict) -> any:
    return client.post("/api/v1/waitlist", json=payload)


def test_waitlist_new_signup_jsonl_fallback(tmp_path: Path) -> None:
    """New signup persists to JSONL when Postgres is unreachable (never 503)."""
    jsonl_file = tmp_path / "signups.jsonl"
    client = TestClient(app)

    with (
        patch("src.api.waitlist_routes.WAITLIST_JSONL_PATH", jsonl_file),
        patch("src.api.waitlist_routes.session_scope", side_effect=RuntimeError("db down")),
    ):
        res = _jsonl_signup(client, {
            "name": "Aarav Sharma",
            "email": "aarav.waitlist@example.com",
            "phone": "9876543210",
            "interest": "both",
            "utm_source": "linkedin",
        })

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "created"
    assert body.get("already_registered") is not True
    assert body["storage"] == "jsonl"
    assert body["email"] == "aarav.waitlist@example.com"
    assert jsonl_file.exists()
    line = jsonl_file.read_text(encoding="utf-8").strip()
    assert '"email": "aarav.waitlist@example.com"' in line


def test_waitlist_duplicate_email_fallback_to_jsonl(tmp_path: Path) -> None:
    """Duplicate email (case-insensitive) returns 200 with already_registered=true via JSONL."""
    jsonl_file = tmp_path / "signups.jsonl"
    client = TestClient(app)

    with (
        patch("src.api.waitlist_routes.WAITLIST_JSONL_PATH", jsonl_file),
        patch("src.api.waitlist_routes.session_scope", side_effect=RuntimeError("db down")),
    ):
        res1 = _jsonl_signup(client, {
            "name": "Aarav Sharma",
            "email": "AARAV.Waitlist@example.com",
            "interest": "equity",
        })
        assert res1.status_code == 200
        assert res1.json()["status"] == "created"
        assert res1.json()["storage"] == "jsonl"

        res2 = _jsonl_signup(client, {
            "name": "Aarav Sharma",
            "email": "aarav.waitlist@example.com",
            "interest": "mutual_funds",
        })
        assert res2.status_code == 200
        body2 = res2.json()
        assert body2["status"] == "duplicate_updated"
        assert body2["already_registered"] is True
        assert body2["storage"] == "jsonl"

    # Ops endpoint requires staff auth
    unauth = client.get("/api/v1/ops/waitlist")
    assert unauth.status_code == 401

    app.dependency_overrides[ops_staff_dep] = lambda: OpsStaff(
        staff_id="STAFF_TEST", name="Ops", email="ops@sikkawealth.com", role="COMPLIANCE", is_active=True
    )
    try:
        with patch("src.api.waitlist_routes.WAITLIST_JSONL_PATH", jsonl_file):
            ops_res = client.get("/api/v1/ops/waitlist")
            assert ops_res.status_code == 200
            data = ops_res.json()
            assert data["total_count"] >= 1
            assert any(r["email"] == "aarav.waitlist@example.com" for r in data["recent_signups"])
    finally:
        app.dependency_overrides.clear()


def test_waitlist_priority_xray_aggregate_fields(tmp_path: Path) -> None:
    """Aggregate-only X-Ray fields persist safely (no PAN/folios/PDF) and appear in /ops/waitlist."""
    jsonl_file = tmp_path / "signups.jsonl"
    client = TestClient(app)

    with (
        patch("src.api.waitlist_routes.WAITLIST_JSONL_PATH", jsonl_file),
        patch("src.api.waitlist_routes.session_scope", side_effect=RuntimeError("db down")),
    ):
        res = _jsonl_signup(client, {
            "name": "Priya Nair",
            "email": "priya.xray@example.com",
            "interest": "both",
            "utm_source": "xray_priority_walkthrough",
            "lead_tier": "priority_xray",
            "xray_total_inr": 2500000,
            "xray_regular_mf_inr": 1800000,
            "xray_annual_drag_inr": 18900,
        })

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "created"
    assert body["lead_tier"] == "priority_xray"

    app.dependency_overrides[ops_staff_dep] = lambda: OpsStaff(
        staff_id="STAFF_TEST", name="Ops", email="ops@sikkawealth.com", role="COMPLIANCE", is_active=True
    )
    try:
        with (
            patch("src.api.waitlist_routes.WAITLIST_JSONL_PATH", jsonl_file),
            patch("src.api.waitlist_routes.session_scope", side_effect=RuntimeError("db down")),
        ):
            ops_res = client.get("/api/v1/ops/waitlist")
            assert ops_res.status_code == 200
            rows = ops_res.json()["recent_signups"]
            priya = next(r for r in rows if r["email"] == "priya.xray@example.com")
            assert priya["lead_tier"] == "priority_xray"
            assert priya["xray_total_inr"] == 2500000
            assert priya["xray_regular_mf_inr"] == 1800000
            assert priya["xray_annual_drag_inr"] == 18900
            assert priya["lead_score"] == 95
    finally:
        app.dependency_overrides.clear()
