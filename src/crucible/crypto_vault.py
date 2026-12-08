"""AES-256-GCM Encryption Vault for Broker OAuth Tokens & Sensitive Secrets.

Ported and unified from quant-algo-saas/backend/crypto_utils.py.
Requires a 64-character hex ENCRYPTION_KEY in production.
"""

from __future__ import annotations

import os
from functools import lru_cache

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.config import get_settings

_DEV_FALLBACK_HEX = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"


@lru_cache(maxsize=4)
def _derive_key(raw_key: str, app_env: str) -> bytes:
    key_hex = raw_key.strip()
    if not key_hex:
        if app_env != "production":
            key_hex = _DEV_FALLBACK_HEX
        else:
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: ENCRYPTION_KEY must be set in production "
                "(64-character hex string)."
            )
    if len(key_hex) != 64:
        raise ValueError("ENCRYPTION_KEY must be a 32-byte hex string (64 characters).")
    key = bytes.fromhex(key_hex)
    if len(key) != 32:
        raise ValueError("Decoded ENCRYPTION_KEY is not exactly 32 bytes.")
    return key


def _get_aesgcm() -> AESGCM:
    settings = get_settings()
    raw = settings.encryption_key or os.getenv("ENCRYPTION_KEY", "")
    return AESGCM(_derive_key(raw, settings.app_env))


def encrypt_secret(plaintext: str) -> tuple[str, str, str]:
    """Encrypt plaintext using AES-256-GCM -> (encrypted_hex, iv_hex, auth_tag_hex)."""
    if not plaintext:
        raise ValueError("Cannot encrypt empty secret.")
    aesgcm = _get_aesgcm()
    iv = os.urandom(12)
    ciphertext_with_tag = aesgcm.encrypt(iv, plaintext.encode("utf-8"), None)
    encrypted = ciphertext_with_tag[:-16]
    auth_tag = ciphertext_with_tag[-16:]
    return encrypted.hex(), iv.hex(), auth_tag.hex()


def decrypt_secret(encrypted_hex: str, iv_hex: str, auth_tag_hex: str) -> str:
    """Decrypt AES-256-GCM payload -> original UTF-8 string."""
    if not encrypted_hex or not iv_hex or not auth_tag_hex:
        raise ValueError("Missing encrypted data, IV, or auth tag.")
    aesgcm = _get_aesgcm()
    ciphertext_with_tag = bytes.fromhex(encrypted_hex) + bytes.fromhex(auth_tag_hex)
    plaintext = aesgcm.decrypt(bytes.fromhex(iv_hex), ciphertext_with_tag, None)
    return plaintext.decode("utf-8")
