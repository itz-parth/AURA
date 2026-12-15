import pytest
from fastapi.testclient import TestClient
from app.main import fastapi_app


client = TestClient(fastapi_app)


def test_app_imports_and_routes_registered():
    assert len(fastapi_app.routes) > 0


def test_register_endpoint_exists():
    response = client.post("/auth/register", json={})
    assert response.status_code in (400, 422)


def test_login_endpoint_exists():
    response = client.post("/auth/login", json={})
    assert response.status_code in (400, 422)


def test_music_search_endpoint_exists():
    response = client.get("/music/search")
    assert response.status_code in (400, 422)


@pytest.mark.asyncio
async def test_health_endpoint_answers_get_and_head(async_client):
    response = await async_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

    assert (await async_client.head("/health")).status_code == 200


@pytest.mark.asyncio
async def test_health_endpoint_returns_503_when_redis_unavailable(
    async_client, monkeypatch
):
    import app.main as main

    class FailingRedis:
        async def ping(self):
            raise main.redis.RedisError("redis unavailable")

    monkeypatch.setattr(main, "redis_client", FailingRedis())

    response = await async_client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "redis unavailable"


def test_security_headers_present_on_response():
    response = client.post("/auth/login", json={})
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
