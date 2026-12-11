"""
Pytest configuration for the WealthCrucible test suite.

Custom markers:
    integration: Tests that hit external services (backtest baskets, ops console, etc.).
                 Skip with: pytest -m "not integration"
"""

import pytest
from fastapi import Header


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integration: mark test as integration test (slow, external-facing)",
    )


@pytest.fixture(autouse=True)
def ops_header_test_override(request):
    """Allow legacy route tests to select staff without weakening runtime auth."""
    module_name = request.module.__name__.rsplit(".", 1)[-1]
    if module_name not in {"test_crm_telemetry", "test_ops_rebuild", "test_ibor_ops_pipeline"}:
        yield
        return

    from src.api.app import app
    from src.api.ops_auth import ops_csrf_dep, ops_staff_dep
    from src.db.models import OpsStaff
    from src.db.session import session_scope

    created_default_staff = False
    with session_scope() as session:
        default_staff = session.query(OpsStaff).filter_by(staff_id="TEST_DEFAULT_OPS").one_or_none()
        if default_staff is None:
            session.add(OpsStaff(
                staff_id="TEST_DEFAULT_OPS",
                name="Test Ops Actor",
                email="test-ops-actor@ops.local",
                role="TECH_ADMIN",
                is_active=True,
            ))
            created_default_staff = True

    def test_staff_dependency(x_ops_staff: str | None = Header(default=None)) -> OpsStaff | None:
        staff_id = x_ops_staff or "TEST_DEFAULT_OPS"
        with session_scope() as session:
            staff = (
                session.query(OpsStaff)
                .filter_by(staff_id=staff_id, is_active=True)
                .one_or_none()
            )
            if staff is not None:
                session.expunge(staff)
            return staff

    previous = app.dependency_overrides.get(ops_staff_dep)
    previous_csrf = app.dependency_overrides.get(ops_csrf_dep)
    app.dependency_overrides[ops_staff_dep] = test_staff_dependency
    app.dependency_overrides[ops_csrf_dep] = lambda: None
    yield
    if previous is None:
        app.dependency_overrides.pop(ops_staff_dep, None)
    else:
        app.dependency_overrides[ops_staff_dep] = previous
    if previous_csrf is None:
        app.dependency_overrides.pop(ops_csrf_dep, None)
    else:
        app.dependency_overrides[ops_csrf_dep] = previous_csrf
    if created_default_staff:
        with session_scope() as session:
            session.query(OpsStaff).filter_by(staff_id="TEST_DEFAULT_OPS").delete()
