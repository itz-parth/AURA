from types import SimpleNamespace

import pytest
from httpx import AsyncClient
from httpx._transports.asgi import ASGITransport

from app.core.deps import get_current_user
from app.main import fastapi_app

from .helpers import HOST_ID


@pytest.fixture
async def api():
    fastapi_app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=HOST_ID
    )
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    fastapi_app.dependency_overrides.pop(get_current_user, None)
