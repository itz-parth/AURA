import pytest

from app.routes import room as room_routes

from .helpers import make_room


@pytest.mark.asyncio
async def test_add_to_queue_rejects_non_host(api, monkeypatch):
    room = make_room(host_id="someone-else")

    async def get_room(code):
        return room

    async def save_room(code, updated_room):
        raise AssertionError("room should not be saved")

    monkeypatch.setattr(room_routes, "_get_room", get_room)
    monkeypatch.setattr(room_routes, "_save_room", save_room)

    response = await api.post(
        "/rooms/123456/queue", json={"videoId": "track-1", "title": "Track 1"}
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_add_to_queue_autoplays_when_room_is_idle(api, monkeypatch):
    room = make_room()
    saved = {}

    async def get_room(code):
        return room

    async def save_room(code, updated_room):
        saved["code"] = code
        saved["room"] = updated_room

    monkeypatch.setattr(room_routes, "_get_room", get_room)
    monkeypatch.setattr(room_routes, "_save_room", save_room)

    track = {"videoId": "track-1", "title": "Track 1"}
    response = await api.post("/rooms/123456/queue", json=track)

    assert response.status_code == 200
    body = response.json()
    assert body["now_playing"] == track
    assert body["queue"] == []
    assert body["is_playing"] is True
    assert saved["room"]["now_playing"] == track


@pytest.mark.asyncio
async def test_next_track_returns_404_when_room_is_missing(api, monkeypatch):
    async def get_room(code):
        return None

    monkeypatch.setattr(room_routes, "_get_room", get_room)

    response = await api.post("/rooms/000000/next")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_next_track_rejects_non_host(api, monkeypatch):
    room = make_room(host_id="someone-else")

    async def get_room(code):
        return room

    async def save_room(code, updated_room):
        raise AssertionError("room should not be saved")

    monkeypatch.setattr(room_routes, "_get_room", get_room)
    monkeypatch.setattr(room_routes, "_save_room", save_room)

    response = await api.post("/rooms/123456/next")

    assert response.status_code == 403
