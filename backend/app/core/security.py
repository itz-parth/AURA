import hashlib
import ipaddress
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi.security import OAuth2PasswordBearer
from jose import jwt
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ALGORITHM,
    REFRESH_TOKEN_EXPIRE_MINUTES,
    SECRET_KEY,
)
from app.models.session import Session

__all__ = [
    "InvalidTokenError",
    "TokenExpiredError",
    "oauth2_scheme",
    "verify_password",
    "get_password_hash",
    "create_access_token",
    "create_refresh_token",
    "validate_refresh_token",
    "rotate_refresh_token",
    "revoke_refresh_token",
    "decode_access_token",
]


class InvalidTokenError(Exception):
    pass


class TokenExpiredError(Exception):
    pass

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def verify_password(plain_password, hashed_password):
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def get_password_hash(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def _sanitize_ip(ip_address: str | None) -> str | None:
    """Return a valid IP string for PostgreSQL INET, or None if invalid."""
    if not ip_address:
        return None
    try:
        return str(ipaddress.ip_address(ip_address.strip()))
    except ValueError:
        return None


def _build_session(
    user_id,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[str, Session]:
    token = secrets.token_urlsafe(64)
    hashed_token = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)

    session = Session(
        user_id=user_id,
        hashed_token=hashed_token,
        ip_address=_sanitize_ip(ip_address),
        user_agent=user_agent[:512] if user_agent is not None else None,
        created_at=now,
        last_used=now,
        expires_at=now + timedelta(minutes=REFRESH_TOKEN_EXPIRE_MINUTES),
    )
    return token, session


async def create_refresh_token(
    db: AsyncSession,
    user_id,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> str:
    token, session = _build_session(user_id, ip_address=ip_address, user_agent=user_agent)
    db.add(session)
    await db.commit()
    return token


async def validate_refresh_token(
    db: AsyncSession, token: str, *, for_update: bool = False
) -> Session:
    hashed = hashlib.sha256(token.encode("utf-8")).hexdigest()
    stmt = select(Session).where(Session.hashed_token == hashed)
    if for_update:
        stmt = stmt.with_for_update()
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()

    if not session:
        raise InvalidTokenError("Invalid or revoked refresh token")

    if session.revoked_at is not None:
        now = datetime.now(timezone.utc)
        await db.execute(
            update(Session)
            .where(Session.user_id == session.user_id, Session.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await db.commit()
        raise InvalidTokenError("Invalid or revoked refresh token")

    if session.expires_at < datetime.now(timezone.utc):
        raise TokenExpiredError("Refresh token expired")

    return session


async def revoke_refresh_token(db: AsyncSession, token: str) -> None:
    """Revoke a single refresh token session if it exists and is active."""
    hashed = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    await db.execute(
        update(Session)
        .where(Session.hashed_token == hashed, Session.revoked_at.is_(None))
        .values(revoked_at=now, last_used=now)
    )
    await db.commit()


async def rotate_refresh_token(
    db: AsyncSession,
    old_session: Session,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    old_session.revoked_at = now
    old_session.last_used = now

    new_token, new_session = _build_session(
        old_session.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(new_session)
    await db.commit()
    return new_token


def decode_access_token(token: str) -> dict:
    """Decode and validate access token. Returns payload dict or raises InvalidTokenError."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("Access token expired")
    except jwt.JWTError:
        raise InvalidTokenError("Invalid access token")