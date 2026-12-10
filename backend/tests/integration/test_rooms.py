import json
from types import SimpleNamespace

import pytest
from httpx import AsyncClient
from httpx._transports.asgi import ASGITransport

from app.main import fastapi_app
from app.core.config import REDIS_URL
from app.core.deps import get_current_user
from app.store import new_room

import redis.asyncio as redis


@pytest.mark.asyncio
async def test_next_track_advances_single_queued_item(redis_conn):
    code = "999992"
    room = new_room(1)
    room["now_playing"] = {"videoId": "track1", "title": "Track 1"}
    room["queue"] = [{"videoId": "track2", "title": "Track 2"}]
    room["is_playing"] = True

    rclient = redis.from_url(REDIS_URL, decode_responses=True)
    try:
        await rclient.set(f"aura:room:{code}", json.dumps(room))

        fastapi_app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1)
        try:
            transport = ASGITransport(app=fastapi_app)
            async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
                res1 = await ac.post(f"/rooms/{code}/next")
                assert res1.status_code == 200
                body1 = res1.json()
                assert body1["now_playing"]["videoId"] == "track2"
                assert body1["queue"] == []
                assert body1["is_playing"] is True

                res2 = await ac.post(f"/rooms/{code}/next")
                assert res2.status_code == 200
                body2 = res2.json()
                assert body2["now_playing"] is None
                assert body2["queue"] == []
                assert body2["is_playing"] is False
        finally:
            fastapi_app.dependency_overrides.pop(get_current_user, None)
    finally:
        await rclient.delete(f"aura:room:{code}")
        await rclient.aclose()
