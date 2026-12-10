import pytest
from app.models.user import User
from app.database.connection import async_session
from sqlalchemy import select


@pytest.mark.asyncio
async def test_full_auth_workflow(async_client, db_session):
    reg_resp = await async_client.post(
        "/auth/register",
        json={
            "username": "e2e_user",
            "email": "e2e@example.com",
            "password": "Str0ng!Pass123",
        },
    )
    assert reg_resp.status_code == 200, reg_resp.text
    reg_body = reg_resp.json()
    assert reg_body["username"] == "e2e_user"
    assert reg_body["email"] == "e2e@example.com"
    user_id = reg_body["id"]

    login_resp = await async_client.post(
        "/auth/login",
        json={"email": "e2e@example.com", "password": "Str0ng!Pass123"},
    )
    assert login_resp.status_code == 200, login_resp.text
    login_body = login_resp.json()
    assert login_body["access_token"] is not None
    access_token = login_body["access_token"]

    set_cookie = login_resp.headers.get("set-cookie", "")
    assert "refresh_token=" in set_cookie

    me_resp = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_resp.status_code in (200, 404)

    async with async_session() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
    assert user is not None
    assert user.email == "e2e@example.com"


@pytest.mark.asyncio
async def test_refresh_token_rotation_workflow(async_client, db_session):
    await async_client.post(
        "/auth/register",
        json={
            "username": "refresh_user",
            "email": "refresh@example.com",
            "password": "Str0ng!Pass123",
        },
    )
    login_resp = await async_client.post(
        "/auth/login",
        json={"email": "refresh@example.com", "password": "Str0ng!Pass123"},
    )
    assert login_resp.status_code == 200

    old_refresh = login_resp.cookies["refresh_token"]

    refresh_resp = await async_client.post(
        "/auth/refresh",
        cookies={"refresh_token": old_refresh},
    )
    assert refresh_resp.status_code == 200, refresh_resp.text

    new_refresh = refresh_resp.cookies.get("refresh_token")
    assert new_refresh is not None
    assert new_refresh != old_refresh
    assert refresh_resp.json()["access_token"] is not None

    replay = await async_client.post(
        "/auth/refresh",
        cookies={"refresh_token": old_refresh},
    )
    assert replay.status_code == 401
