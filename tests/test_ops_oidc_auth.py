from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.app import app
from src.api.ops_auth import ops_csrf_dep, ops_staff_dep
from src.config import get_settings
from src.db.models import Base, OpsAuthSession, OpsOIDCNonce, OpsStaff
from src.db.session import session_scope


@pytest.fixture(scope="module", autouse=True)
def auth_test_database(tmp_path_factory):
    import src.db.session as db_session

    db_dir = tmp_path_factory.mktemp("ops_oidc_db")
    engine = create_engine(
        f"sqlite:///{db_dir / 'ops_oidc_test.db'}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    previous_engine = db_session._engine
    previous_factory = db_session.SessionLocal
    db_session._engine = engine
    db_session.SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    try:
        yield
    finally:
        db_session._engine = previous_engine
        db_session.SessionLocal = previous_factory
        engine.dispose()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_settings(monkeypatch):
    from src.api import ops_oidc

    settings = get_settings()
    monkeypatch.setattr(settings, "google_oidc_client_id", "ops-test-client")
    monkeypatch.setattr(settings, "ops_allowed_email_domain", "sikkawealth.com")
    monkeypatch.setattr(settings, "ops_cookie_secure", False)
    monkeypatch.setattr(settings, "ops_session_ttl_hours", 1)
    monkeypatch.setattr(ops_oidc, "check_rate_limit", lambda key, max_requests=10: True)
    app.dependency_overrides.pop(ops_staff_dep, None)
    app.dependency_overrides.pop(ops_csrf_dep, None)
    with session_scope() as session:
        session.query(OpsAuthSession).delete()
        session.query(OpsOIDCNonce).delete()
        session.query(OpsStaff).filter(OpsStaff.email.like("%@sikkawealth.com")).delete(
            synchronize_session=False
        )
        session.add(
            OpsStaff(
                staff_id="OIDC_TEST_STAFF",
                name="Ops Tester",
                email="ops.tester@sikkawealth.com",
                role="TECH_ADMIN",
                is_active=True,
            )
        )
    return settings


def _issue_nonce(client: TestClient) -> str:
    response = client.get("/ops/auth/nonce")
    assert response.status_code == 200
    return response.json()["nonce"]


def _login(client: TestClient, nonce: str) -> object:
    return client.post(
        "/ops/auth/google",
        headers={"Origin": "http://testserver"},
        json={"credential": "mock-google-token", "nonce": nonce},
    )


def test_ops_page_api_and_static_html_require_a_session(client, auth_settings):
    page = client.get("/ops")
    assert page.status_code == 200
    assert "Sign in" in page.text
    assert client.get("/console").status_code == 200
    assert client.get("/static/ops_console.html").status_code == 404
    assert (
        client.get("/ops/api/v1/clients", headers={"X-Ops-Staff": "OIDC_TEST_STAFF"}).status_code
        == 401
    )


def test_google_login_issues_active_staff_session_and_logout_revokes_it(
    client, auth_settings, monkeypatch
):
    from src.api import ops_oidc

    nonce = _issue_nonce(client)
    monkeypatch.setattr(
        ops_oidc,
        "_verify_google_credential",
        lambda credential, client_id: {
            "nonce": nonce,
            "email": "ops.tester@sikkawealth.com",
            "email_verified": True,
            "hd": "sikkawealth.com",
        },
    )

    login = _login(client, nonce)
    assert login.status_code == 200
    assert login.json()["staff"]["staff_id"] == "OIDC_TEST_STAFF"
    cookie = login.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/ops" in cookie
    assert client.get("/ops/auth/me").json()["email"] == "ops.tester@sikkawealth.com"
    assert "const API" in client.get("/ops").text
    assert client.get("/ops/api/v1/clients").status_code == 200
    csrf_response = client.post(
        "/ops/api/v1/staging/approve-batch",
        json={"client_ids": [], "approved_by": "ignored"},
    )
    assert csrf_response.status_code == 403
    assert csrf_response.json()["detail"] == "Ops request origin is not allowed."

    logout = client.post("/ops/auth/logout", headers={"Origin": "http://testserver"})
    assert logout.status_code == 200
    assert client.get("/ops/auth/me").status_code == 401
    assert client.get("/ops/api/v1/clients").status_code == 401


@pytest.mark.parametrize(
    "claims",
    [
        {"email": "ops.tester@example.com", "email_verified": True, "hd": "example.com"},
        {"email": "unknown@sikkawealth.com", "email_verified": True, "hd": "sikkawealth.com"},
        {"email": "ops.tester@sikkawealth.com", "email_verified": False, "hd": "sikkawealth.com"},
    ],
)
def test_google_login_rejects_domain_verification_or_allowlist_failures(
    client, auth_settings, monkeypatch, claims
):
    from src.api import ops_oidc

    nonce = _issue_nonce(client)
    verified_claims = {**claims, "nonce": nonce}
    monkeypatch.setattr(
        ops_oidc, "_verify_google_credential", lambda credential, client_id: verified_claims
    )
    response = _login(client, nonce)
    assert response.status_code == 403
    assert client.get("/ops/auth/me").status_code == 401


def test_expired_session_is_rejected(client, auth_settings, monkeypatch):
    from src.api import ops_oidc

    nonce = _issue_nonce(client)
    monkeypatch.setattr(
        ops_oidc,
        "_verify_google_credential",
        lambda credential, client_id: {
            "nonce": nonce,
            "email": "ops.tester@sikkawealth.com",
            "email_verified": True,
            "hd": "sikkawealth.com",
        },
    )
    assert _login(client, nonce).status_code == 200
    with session_scope() as session:
        auth_session = session.query(OpsAuthSession).one()
        auth_session.expires_at = datetime.utcnow()
    assert client.get("/ops/auth/me").status_code == 401


def test_inactive_staff_is_not_authorized(client, auth_settings, monkeypatch):
    from src.api import ops_oidc

    nonce = _issue_nonce(client)
    monkeypatch.setattr(
        ops_oidc,
        "_verify_google_credential",
        lambda credential, client_id: {
            "nonce": nonce,
            "email": "ops.tester@sikkawealth.com",
            "email_verified": True,
            "hd": "sikkawealth.com",
        },
    )
    with session_scope() as session:
        session.query(OpsStaff).filter_by(staff_id="OIDC_TEST_STAFF").update({"is_active": False})
    assert _login(client, nonce).status_code == 403
    assert client.get("/ops/auth/me").status_code == 401


def test_login_rate_limit_is_enforced(client, auth_settings, monkeypatch):
    from src.api import ops_oidc

    nonce = _issue_nonce(client)
    monkeypatch.setattr(ops_oidc, "check_rate_limit", lambda key, max_requests=10: False)
    response = _login(client, nonce)
    assert response.status_code == 429


def test_staff_provisioning_checks_domain_and_revokes_sessions(auth_settings):
    from scripts.provision_ops_staff import add_staff, set_staff_active

    with pytest.raises(ValueError, match="must belong"):
        add_staff("person@example.com", "Person", "TECH_ADMIN")
    with pytest.raises(ValueError, match="valid email"):
        add_staff("@sikkawealth.com", "Person", "TECH_ADMIN")
    with pytest.raises(ValueError, match="valid email"):
        add_staff("person@@sikkawealth.com", "Person", "TECH_ADMIN")

    staff_id = add_staff("new.person@sikkawealth.com", "New Person", "OPS_SUPPORT")
    with session_scope() as session:
        session.add(
            OpsAuthSession(
                staff_id=staff_id,
                token_hash="a" * 64,
                expires_at=datetime.utcnow(),
            )
        )

    assert set_staff_active("NEW.PERSON@sikkawealth.com", False) == staff_id
    with session_scope() as session:
        auth_session = session.query(OpsAuthSession).filter_by(token_hash="a" * 64).one()
        assert auth_session.revoked_at is not None
