from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.config import get_settings


ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=64)
    return "scrypt$16384$8$1$" + base64.urlsafe_b64encode(salt).decode() + "$" + base64.urlsafe_b64encode(derived).decode()


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, n, r, p, salt_b64, digest_b64 = encoded.split("$", 5)
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_b64.encode())
        expected = base64.urlsafe_b64decode(digest_b64.encode())
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _create_token(subject: str, token_type: str, expires_delta: timedelta, extra: dict[str, Any] | None = None) -> tuple[str, str, datetime]:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + expires_delta
    jti = secrets.token_hex(16)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "iss": "linkpulse-studio",
        "aud": "linkpulse-users",
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM), jti, expires_at


def create_access_token(user_id: str, workspace_id: str | None = None, role: str = "member") -> tuple[str, datetime]:
    settings = get_settings()
    token, _jti, expires_at = _create_token(
        user_id,
        "access",
        timedelta(minutes=settings.access_token_minutes),
        {"workspace_id": workspace_id, "role": role},
    )
    return token, expires_at


def create_refresh_token(user_id: str) -> tuple[str, str, datetime]:
    settings = get_settings()
    return _create_token(user_id, "refresh", timedelta(days=settings.refresh_token_days))


def decode_token(token: str, expected_type: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[ALGORITHM],
        audience="linkpulse-users",
        issuer="linkpulse-studio",
    )
    if expected_type and payload.get("type") != expected_type:
        raise jwt.InvalidTokenError("Unexpected token type")
    return payload


def stable_hash(value: str, namespace: str = "default") -> str:
    settings = get_settings()
    return hmac.new(
        settings.secret_key.encode("utf-8"),
        f"{namespace}:{value}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def make_unlock_token(slug: str, minutes: int = 30) -> str:
    expires = int((datetime.now(timezone.utc) + timedelta(minutes=minutes)).timestamp())
    value = f"{slug}:{expires}"
    signature = stable_hash(value, "unlock")
    return base64.urlsafe_b64encode(f"{value}:{signature}".encode()).decode()


def verify_unlock_token(token: str | None, slug: str) -> bool:
    if not token:
        return False
    try:
        decoded = base64.urlsafe_b64decode(token.encode()).decode()
        token_slug, expires_raw, signature = decoded.rsplit(":", 2)
        value = f"{token_slug}:{expires_raw}"
        if token_slug != slug or int(expires_raw) < int(datetime.now(timezone.utc).timestamp()):
            return False
        return hmac.compare_digest(signature, stable_hash(value, "unlock"))
    except (ValueError, UnicodeDecodeError):
        return False
