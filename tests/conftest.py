"""
Pytest configuration for the WealthCrucible test suite.

Custom markers:
    integration: Tests that hit external services (backtest baskets, ops console, etc.).
                 Skip with: pytest -m "not integration"
"""

import pytest


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integration: mark test as integration test (slow, external-facing)",
    )
