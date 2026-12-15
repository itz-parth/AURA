from typing import AsyncGenerator

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient
from httpx._transports.asgi import ASGITransport

from app.main import fastapi_app
from app.database.connection import async_session, engine
from app.database.redis import redis_client


def pytest_configure(config: pytest.Config) -> None:
    """Fail fast when pytest-asyncio is too old for this suite's config.

    ``pytest.ini`` relies on ``asyncio_default_test_loop_scope`` to run every
    test on one event loop. Releases before 1.0 ignore that option and silently
    fall back to a fresh loop per test, which makes the module-level engine and
    Redis client reuse connections from closed loops.
    """
    try:
        config.getini("asyncio_default_test_loop_scope")
    except ValueError as exc:
        raise pytest.UsageError(
            "pytest-asyncio >= 1.0 is required: pytest.ini sets "
            "asyncio_default_test_loop_scope. Install backend/requirements-dev.txt."
        ) from exc


@pytest.fixture
def test_client() -> TestClient:
    return TestClient(fastapi_app)


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture
async def db_session() -> AsyncGenerator:
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def db_engine():
    return engine


@pytest.fixture
async def redis_conn() -> AsyncGenerator:
    yield redis_client
    try:
        async for key in redis_client.scan_iter("aura:room:*"):
            await redis_client.delete(key)
    except Exception:
        pass


@pytest.fixture
def override_get_current_user():
    from types import SimpleNamespace
    from app.core.deps import get_current_user

    stub_user = SimpleNamespace(id="00000000-0000-0000-0000-000000000000",
                                email="test@example.com",
                                username="testuser",
                                is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: stub_user
    yield stub_user.id
    fastapi_app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def auth_headers() -> dict:
    from app.core.security import create_access_token
    token = create_access_token(data={"sub": "test@example.com"})
    return {"Authorization": f"Bearer {token}"}
