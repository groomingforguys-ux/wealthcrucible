"""Phase 1 hardening tests: public rate limiting, security headers, and AWS Secrets Manager loader."""

from __future__ import annotations

import json
import os
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.api.rate_limit import get_rate_limiter
from src.utils.secrets_loader import load_aws_secrets_into_env


def test_secrets_loader_populates_missing_env_only(monkeypatch):
    monkeypatch.setenv("EXISTING_KEY", "keep-me")
    monkeypatch.delenv("NEW_SECRET_KEY", raising=False)
    monkeypatch.delenv("JSON_SECRET_KEY", raising=False)

    fake_client = MagicMock()
    fake_client.get_secret_value.return_value = {
        "SecretString": json.dumps(
            {
                "EXISTING_KEY": "do-not-overwrite",
                "NEW_SECRET_KEY": "loaded-from-aws",
                "JSON_SECRET_KEY": ["a", "b"],
            }
        )
    }

    loaded = load_aws_secrets_into_env(secret_id="sikka/prod/api", client=fake_client, fail_fast=False)
    assert os.environ["EXISTING_KEY"] == "keep-me"
    assert os.environ["NEW_SECRET_KEY"] == "loaded-from-aws"
    assert os.environ["JSON_SECRET_KEY"] == '["a", "b"]'
    assert "NEW_SECRET_KEY" in loaded
    assert "EXISTING_KEY" not in loaded


def test_secrets_loader_fail_fast_in_prod():
    fake_client = MagicMock()
    fake_client.get_secret_value.side_effect = RuntimeError("AccessDenied")
    with pytest.raises(RuntimeError, match="Failed to load required AWS secret"):
        load_aws_secrets_into_env(secret_id="sikka/prod/api", client=fake_client, fail_fast=True)


def test_rate_limit_zero_limit_and_xff_spoof_resistance(monkeypatch):
    get_rate_limiter().reset()
    monkeypatch.setenv("SIKKA_RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("SIKKA_PUBLIC_RATE_LIMIT_PER_MIN", "0")

    client = TestClient(app)
    payload = {"lots": []}

    # Even with limit=0 (clamped to 1) and spoofed X-Forwarded-For from untrusted testclient,
    # 2nd request must be blocked with 429 + security + CORS headers.
    r1 = client.post(
        "/api/v1/personalization/xray",
        json=payload,
        headers={"Origin": "https://sikkawealth.com", "X-Forwarded-For": "1.2.3.4"},
    )
    assert r1.status_code == 200
    assert r1.headers.get("X-Content-Type-Options") == "nosniff"
    assert r1.headers.get("X-Frame-Options") == "DENY"

    r2 = client.post(
        "/api/v1/personalization/xray",
        json=payload,
        headers={"Origin": "https://sikkawealth.com", "X-Forwarded-For": "5.6.7.8"},
    )
    assert r2.status_code == 429
    assert int(r2.headers["Retry-After"]) >= 1
    assert r2.headers.get("X-Content-Type-Options") == "nosniff"
    assert r2.headers.get("Access-Control-Allow-Origin") == "https://sikkawealth.com"
    get_rate_limiter().reset()
