from datetime import datetime, timedelta, timezone

import pytest

from app.core.security import (
    InvalidTokenError,
    TokenExpiredError,
    validate_refresh_token,
)

from .security_test_utils import FakeDb, make_session


@pytest.mark.asyncio
async def test_validate_refresh_token_returns_active_session():
    session = make_session()
    db = FakeDb(found=session)

    result = await validate_refresh_token(db, "token")

    assert result is session


@pytest.mark.asyncio
async def test_validate_refresh_token_rejects_unknown_token():
    db = FakeDb(found=None)

    with pytest.raises(InvalidTokenError):
        await validate_refresh_token(db, "token")


@pytest.mark.asyncio
async def test_validate_refresh_token_rejects_revoked_token():
    session = make_session(revoked_at=datetime.now(timezone.utc))
    db = FakeDb(found=session)

    with pytest.raises(InvalidTokenError):
        await validate_refresh_token(db, "token")


@pytest.mark.asyncio
async def test_validate_refresh_token_rejects_expired_token():
    session = make_session(
        expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)
    )
    db = FakeDb(found=session)

    with pytest.raises(TokenExpiredError):
        await validate_refresh_token(db, "token")
