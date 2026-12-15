import pytest

from app.routes import room as room_routes

from .helpers import HOST_ID, make_room


@pytest.mark.asyncio
async def test_create_room_returns_code_and_persists_room(api, monkeypatch):
    saved = {}

    async def save_room_if_not_exists(code, room):
        saved["code"] = code
        saved["room"] = room
        return True

    monkeypatch.setattr(
        room_routes, "_save_room_if_not_exists", save_room_if_not_exists
    )

    response = await api.post("/rooms/", json={"name": "Late Night"})

    assert response.status_code == 200
    body = response.json()
    assert len(body["code"]) == 6
    assert body["code"].isdigit()
    assert body["room"]["name"] == "Late Night"
    assert body["room"]["host_id"] == HOST_ID
    assert saved["code"] == body["code"]
    assert saved["room"] == body["room"]


@pytest.mark.asyncio
async def test_get_room_returns_room(api, monkeypatch):
    room = make_room()

    async def get_room(code):
        return room

    monkeypatch.setattr(room_routes, "_get_room", get_room)

    response = await api.get("/rooms/123456")

    assert response.status_code == 200
    assert response.json() == {"code": "123456", "room": room}


@pytest.mark.asyncio
async def test_get_room_returns_404_when_missing(api, monkeypatch):
    async def get_room(code):
        return None

    monkeypatch.setattr(room_routes, "_get_room", get_room)

    response = await api.get("/rooms/000000")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_room_requires_auth():
    from httpx import AsyncClient
    from httpx._transports.asgi import ASGITransport
    from app.main import fastapi_app

    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/rooms/123456")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_room_strips_host_id_for_non_host(api, monkeypatch):
    room = make_room(host_id="someone-else")

    async def get_room(code):
        return room

    monkeypatch.setattr(room_routes, "_get_room", get_room)

    response = await api.get("/rooms/123456")

    assert response.status_code == 200
    body = response.json()
    assert "host_id" not in body["room"]
    assert body["room"]["name"] == room["name"]


@pytest.mark.asyncio
async def test_create_room_rejects_invalid_or_long_name(api):
    res_non_str = await api.post("/rooms/", json={"name": 12345})
    assert res_non_str.status_code == 422

    res_long = await api.post("/rooms/", json={"name": "a" * 81})
    assert res_long.status_code == 422


@pytest.mark.asyncio
async def test_create_room_returns_503_when_code_allocation_exhausted(api, monkeypatch):
    attempts = 0

    async def always_exists(code, room):
        nonlocal attempts
        attempts += 1
        return False

    monkeypatch.setattr(room_routes, "_save_room_if_not_exists", always_exists)

    response = await api.post("/rooms/", json={"name": "Room"})

    assert response.status_code == 503
    assert attempts == 20
