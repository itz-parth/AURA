import hashlib
from datetime import datetime, timezone

import pytest

from app.core.security import create_refresh_token, rotate_refresh_token

from .security_test_utils import FakeDb, make_session


@pytest.mark.asyncio
async def test_create_refresh_token_stores_hashed_token():
    db = FakeDb()

    token = await create_refresh_token(
        db,
        user_id="user-1",
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert db.commits == 1
    assert len(db.added) == 1
    session = db.added[0]
    assert session.user_id == "user-1"
    assert session.hashed_token == hashlib.sha256(token.encode("utf-8")).hexdigest()
    assert token not in session.hashed_token
    assert session.ip_address == "127.0.0.1"
    assert session.user_agent == "pytest"
    assert session.expires_at > datetime.now(timezone.utc)


@pytest.mark.asyncio
async def test_rotate_refresh_token_revokes_old_session():
    old_session = make_session(hashed_token="old-hash")
    db = FakeDb()

    new_token = await rotate_refresh_token(db, old_session)

    assert old_session.revoked_at is not None
    assert old_session.last_used is not None
    assert db.commits == 1
    assert len(db.added) == 1
    new_session = db.added[0]
    assert new_session.user_id == "user-1"
    assert new_session.hashed_token == hashlib.sha256(
        new_token.encode("utf-8")
    ).hexdigest()
    assert new_session.hashed_token != old_session.hashed_token


@pytest.mark.asyncio
async def test_create_refresh_token_truncates_user_agent():
    db = FakeDb()
    long_ua = "x" * 1000

    await create_refresh_token(db, user_id="user-1", user_agent=long_ua)

    assert len(db.added[0].user_agent) == 512
