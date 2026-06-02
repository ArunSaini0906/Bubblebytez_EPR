from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def _create_token(
    *,
    subject: str,
    role: str,
    token_type: str,
    school_id: int | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    expires = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.jwt_expire_minutes)
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "school_id": school_id,
        "typ": token_type,
        "exp": expires,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(
    subject: str,
    role: str,
    school_id: int | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    return _create_token(
        subject=subject,
        role=role,
        school_id=school_id,
        token_type="access",
        expires_delta=expires_delta,
    )


def create_refresh_token(
    subject: str,
    role: str,
    school_id: int | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    return _create_token(
        subject=subject,
        role=role,
        school_id=school_id,
        token_type="refresh",
        expires_delta=expires_delta or timedelta(days=get_settings().jwt_refresh_expire_days),
    )


def decode_access_token(token: str) -> dict[str, Any] | None:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        token_type = payload.get("typ", "access")
        if token_type != "access":
            return None
        return payload
    except JWTError:
        return None


def decode_refresh_token(token: str) -> dict[str, Any] | None:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        if payload.get("typ") != "refresh":
            return None
        return payload
    except JWTError:
        return None
