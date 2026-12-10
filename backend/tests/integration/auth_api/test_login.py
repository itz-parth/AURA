import pytest
from fastapi import HTTPException, Response

from app.routes.auth import login, register
from app.schemas.authSchema import LoginRequest, SignupRequest

from .helpers import FakeRequest


@pytest.mark.asyncio
async def test_login_returns_access_token_and_sets_cookie(db_session):
    await register(
        SignupRequest(
            username="login_user",
            email="login@example.com",
            password="Str0ng!Pass",
        )
    )

    response = Response()
    login_result = await login(
        LoginRequest(email="login@example.com", password="Str0ng!Pass"),
        request=FakeRequest(),
        response=response,
    )

    assert login_result.access_token is not None
    assert login_result.username == "login_user"
    cookie_header = response.headers.get("set-cookie", "")
    assert "refresh_token=" in cookie_header
    assert "HttpOnly" in cookie_header


@pytest.mark.asyncio
async def test_login_wrong_password_returns_400(db_session):
    await register(
        SignupRequest(
            username="pw_user", email="pw@example.com", password="Str0ng!Pass"
        )
    )

    with pytest.raises(HTTPException) as exc:
        await login(
            LoginRequest(email="pw@example.com", password="WrongPass!"),
            request=FakeRequest(),
            response=Response(),
        )

    assert exc.value.status_code == 400
