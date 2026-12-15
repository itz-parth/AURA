import time

import pytest

from app.routes import room as room_routes

from .helpers import make_room


@pytest.mark.asyncio
async def test_room_state_advances_finished_track(api, monkeypatch):
    queued_track = {"videoId": "track-2", "title": "Track 2", "duration": "3:00"}
    room = make_room(
        now_playing={"videoId": "track-1", "title": "Track 1", "duration": "1:00"},
        start_time=time.time() - 61,
        queue=[queued_track],
        is_playing=True,
    )
    saved = {}

    async def get_room(code):
        return room

    async def save_room(code, updated_room):
        saved["room"] = updated_room

    monkeypatch.setattr(room_routes, "_get_room", get_room)
    monkeypatch.setattr(room_routes, "_save_room", save_room)

    response = await api.get("/rooms/123456/state")

    assert response.status_code == 200
    body = response.json()
    assert body["now_playing"] == queued_track
    assert body["queue"] == []
    assert body["elapsed_seconds"] < 2
    assert saved["room"]["now_playing"] == queued_track


@pytest.mark.asyncio
async def test_room_state_keeps_paused_track_and_frozen_elapsed(api, monkeypatch):
    track = {"videoId": "track-1", "title": "Track 1", "duration": "1:00"}
    queued_track = {"videoId": "track-2", "title": "Track 2", "duration": "3:00"}
    room = make_room(
        now_playing=track,
        start_time=time.time() - 120,
        elapsed_before_pause=61,
        queue=[queued_track],
        is_playing=False,
    )
    saved = {}

    async def get_room(code):
        return room

    async def save_room(code, updated_room):
        saved["room"] = updated_room

    monkeypatch.setattr(room_routes, "_get_room", get_room)
    monkeypatch.setattr(room_routes, "_save_room", save_room)

    response = await api.get("/rooms/123456/state")

    assert response.status_code == 200
    body = response.json()
    assert body["now_playing"] == track
    assert body["queue"] == [queued_track]
    assert body["is_playing"] is False
    assert body["elapsed_seconds"] == 61
    assert saved["room"]["now_playing"] == track


@pytest.mark.asyncio
async def test_room_state_promotes_queue_when_idle(api, monkeypatch):
    queued_track = {"videoId": "track-2", "title": "Track 2"}
    room = make_room(now_playing=None, queue=[queued_track])
    saved = {}

    async def get_room(code):
        return room

    async def save_room(code, updated_room):
        saved["room"] = updated_room

    monkeypatch.setattr(room_routes, "_get_room", get_room)
    monkeypatch.setattr(room_routes, "_save_room", save_room)

    response = await api.get("/rooms/123456/state")

    assert response.status_code == 200
    body = response.json()
    assert body["now_playing"] == queued_track
    assert body["queue"] == []
    assert saved["room"]["now_playing"] == queued_track


@pytest.mark.asyncio
async def test_room_state_requires_auth():
    from httpx import AsyncClient
    from httpx._transports.asgi import ASGITransport
    from app.main import fastapi_app

    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/rooms/123456/state")
    assert response.status_code == 401
