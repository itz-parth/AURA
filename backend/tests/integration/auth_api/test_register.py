import pytest
from fastapi import HTTPException

from app.routes.auth import register
from app.schemas.authSchema import SignupRequest


@pytest.mark.asyncio
async def test_register_creates_user_in_database(db_session):
    req = SignupRequest(
        username="int_user", email="int@example.com", password="Str0ng!Pass"
    )

    response = await register(req)

    assert response.username == "int_user"
    assert response.email == "int@example.com"
    assert response.id is not None

    from sqlalchemy import select

    from app.models.user import User

    result = await db_session.execute(
        select(User).where(User.email == "int@example.com")
    )
    user = result.scalar_one_or_none()
    assert user is not None
    assert user.username == "int_user"
    assert user.hashed_password != "Str0ng!Pass"


@pytest.mark.asyncio
async def test_register_duplicate_username_returns_400(db_session):
    first = SignupRequest(
        username="dup_username",
        email="dup_username_1@example.com",
        password="Str0ng!Pass",
    )
    await register(first)

    with pytest.raises(HTTPException) as exc:
        await register(
            SignupRequest(
                username="dup_username",
                email="dup_username_2@example.com",
                password="Str0ng!Pass",
            )
        )

    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_register_duplicate_email_returns_400(db_session):
    req = SignupRequest(
        username="dup_user", email="dup@example.com", password="Str0ng!Pass"
    )
    await register(req)

    with pytest.raises(HTTPException) as exc:
        await register(req)

    assert exc.value.status_code == 400
