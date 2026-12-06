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


def test_next_track_advances_single_queued_item():
    import asyncio
    import json
    from types import SimpleNamespace

    import redis.asyncio as redis
    from httpx import AsyncClient
    from httpx._transports.asgi import ASGITransport

    from app.core.config import REDIS_URL
    from app.core.deps import get_current_user
    from app.store import new_room

    code = "999991"
    room = new_room(1)
    room["now_playing"] = {"videoId": "track1", "title": "Track 1"}
    room["queue"] = [{"videoId": "track2", "title": "Track 2"}]
    room["is_playing"] = True

    async def _run():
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

    asyncio.run(_run())


def test_high_res_thumbnail_upscales_ytmusic_url():
    from app.routes.music import _get_high_res_thumbnail

    thumbs = [
        {"url": "https://lh3.googleusercontent.com/abc=w60-h60-l90-rj", "width": 60, "height": 60},
        {"url": "https://lh3.googleusercontent.com/abc=w120-h120-l90-rj", "width": 120, "height": 120},
    ]
    assert _get_high_res_thumbnail(thumbs) == "https://lh3.googleusercontent.com/abc=w544-h544-l90-rj"
    assert _get_high_res_thumbnail([]) == ""
