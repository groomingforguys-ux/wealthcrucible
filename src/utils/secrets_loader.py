"""AWS Secrets Manager startup loader with safe .env fallback."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


def load_aws_secrets_into_env(
    secret_id: str | None = None,
    region_name: str | None = None,
    client: Any | None = None,
    fail_fast: bool | None = None,
) -> dict[str, str]:
    """Load key/value secrets from AWS Secrets Manager into os.environ.

    Only populates variables not already set (or empty) in ``os.environ`` so
    explicit env overrides and test fixtures always take precedence.
    When ``fail_fast`` is True (default in production/staging if a secret ID is
    configured), raises on fetch or JSON errors instead of booting with defaults.
    """
    target_secret = (
        secret_id
        or os.getenv("SIKKA_SECRETS_MANAGER_ID")
        or os.getenv("AWS_SECRET_NAME")
        or ""
    ).strip()
    if not target_secret:
        return {}

    env_name = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
    if fail_fast is None:
        fail_fast = env_name in {"production", "staging"}

    region = (region_name or os.getenv("AWS_REGION") or "ap-south-1").strip()
    try:
        if client is None:
            import boto3

            client = boto3.client("secretsmanager", region_name=region)

        resp = client.get_secret_value(SecretId=target_secret)
        secret_str = resp.get("SecretString")
        if not secret_str:
            return {}

        parsed = json.loads(secret_str)
        if not isinstance(parsed, dict):
            msg = f"AWS secret '{target_secret}' is not a JSON object."
            if fail_fast:
                raise RuntimeError(msg)
            logger.warning("%s Skipping.", msg)
            return {}

        loaded: dict[str, str] = {}
        for k, v in parsed.items():
            if not isinstance(k, str) or v is None:
                continue
            val = json.dumps(v) if isinstance(v, (dict, list)) else str(v)
            if not os.environ.get(k):
                os.environ[k] = val
                loaded[k] = "***"
        logger.info("Loaded %d secret keys from AWS Secrets Manager (%s).", len(loaded), target_secret)
        return loaded
    except Exception as exc:
        if fail_fast:
            raise RuntimeError(f"Failed to load required AWS secret '{target_secret}': {exc}") from exc
        logger.warning("AWS Secrets Manager load skipped for '%s': %s", target_secret, exc)
        return {}
