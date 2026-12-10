import pytest
from fastapi import HTTPException, Response

from app.routes.auth import refresh_token

from .helpers import FakeRequest


@pytest.mark.asyncio
async def test_refresh_without_cookie_returns_401():
    with pytest.raises(HTTPException) as exc:
        await refresh_token(request=FakeRequest(), response=Response())

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_refresh_with_invalid_token_returns_401(db_session):
    request = FakeRequest(cookies={"refresh_token": "not-a-valid-token"})

    with pytest.raises(HTTPException) as exc:
        await refresh_token(request=request, response=Response())

    assert exc.value.status_code == 401
