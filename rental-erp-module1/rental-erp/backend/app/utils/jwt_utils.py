"""
JWT helper functions: issue access/refresh tokens and verify them.

Access tokens are short-lived and carry the user's identity + role
so every protected route can authorize without hitting the DB.
Refresh tokens are long-lived, opaque-looking, and their SHA-256
hash is stored in `refresh_tokens` so they can be revoked (logout,
"logout everywhere", or admin-forced logout).
"""

import jwt
import hashlib
import secrets
from datetime import datetime, timezone
from flask import current_app


def _now():
    return datetime.now(timezone.utc)


def create_access_token(user):
    """user: dict with user_id, employee_code, full_name, role_code, branch_id"""
    cfg = current_app.config
    payload = {
        "sub": str(user["user_id"]),
        "employee_code": user["employee_code"],
        "full_name": user["full_name"],
        "role": user["role_code"],
        "branch_id": user["branch_id"],
        "type": "access",
        "iat": _now(),
        "exp": _now() + cfg["JWT_ACCESS_TOKEN_EXPIRES"],
    }
    return jwt.encode(payload, cfg["JWT_SECRET_KEY"], algorithm=cfg["JWT_ALGORITHM"])


def create_refresh_token():
    """Returns (raw_token, token_hash, expires_at) — raw token goes to the
    client, only the hash is persisted server-side."""
    cfg = current_app.config
    raw = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    expires_at = _now() + cfg["JWT_REFRESH_TOKEN_EXPIRES"]
    return raw, token_hash, expires_at


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()


def decode_access_token(token: str):
    """Returns payload dict, or raises jwt.PyJWTError on invalid/expired token."""
    cfg = current_app.config
    return jwt.decode(token, cfg["JWT_SECRET_KEY"], algorithms=[cfg["JWT_ALGORITHM"]])
