import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings
from app.models import RefreshToken, User

password_hash = PasswordHash.recommended()
_dummy_password_hash = password_hash.hash(secrets.token_urlsafe(32))


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, stored_hash: str | None) -> bool:
    return password_hash.verify(password, stored_hash or _dummy_password_hash)


def create_access_token(user: User, settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user.id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "jti": str(uuid4()),
        "typ": "access",
        "ver": user.token_version,
    }
    return jwt.encode(claims, settings.jwt_secret_key.get_secret_value(), algorithm="HS256")


def decode_access_token(token: str, settings: Settings) -> dict[str, object]:
    claims = jwt.decode(token, settings.jwt_secret_key.get_secret_value(), algorithms=["HS256"])
    if claims.get("typ") != "access":
        raise jwt.InvalidTokenError("Wrong token type")
    return claims


def create_refresh_token(
    user: User, settings: Settings, family_id: UUID | None = None
) -> tuple[str, RefreshToken]:
    raw_token = secrets.token_urlsafe(48)
    now = datetime.now(timezone.utc)
    stored_token = RefreshToken(
        user_id=user.id,
        family_id=family_id or uuid4(),
        token_hash=hash_token(raw_token),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    return raw_token, stored_token


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_password_reset_token(settings: Settings) -> tuple[str, datetime]:
    token = secrets.token_urlsafe(48)
    expiry = datetime.now(timezone.utc) + timedelta(minutes=settings.password_reset_expire_minutes)
    return token, expiry
