import io
import json
import urllib.error

import pytest
from fastapi import HTTPException

from app.routes import music


def test_get_high_res_thumbnail_selects_largest_and_upscales():
    thumbnails = [
        {"width": 120, "height": 120, "url": "https://img.example/thumb=w120-h120"},
        {"width": 544, "height": 544, "url": "https://img.example/thumb=w544-h544"},
    ]

    result = music._get_high_res_thumbnail(thumbnails)

    assert result == "https://img.example/thumb=w544-h544"


def test_get_high_res_thumbnail_upscales_cdn_dimensions():
    result = music._get_high_res_thumbnail(
        [{"width": 60, "url": "https://img.example/thumb=w60-h60"}]
    )

    assert result == "https://img.example/thumb=w544-h544"


def test_get_high_res_thumbnail_handles_empty_input():
    assert music._get_high_res_thumbnail(None) == ""
    assert music._get_high_res_thumbnail([]) == ""
    assert music._get_high_res_thumbnail([{"width": 100}]) == ""


@pytest.mark.asyncio
async def test_search_music_maps_results(monkeypatch):
    results = [
        {
            "videoId": "video-1",
            "title": "Track 1",
            "artists": [{"name": "Artist 1"}],
            "duration": "3:30",
            "thumbnails": [
                {"width": 100, "url": "https://img.example/thumb=w100-h100"}
            ],
        },
        {
            "videoId": "video-2",
            "title": "Track 2",
            "artists": [],
            "duration": "2:00",
            "thumbnails": [],
        },
    ]

    def fake_search(query, filter=None, limit=None):
        assert query == "query"
        assert filter == "songs"
        assert limit == 10
        return results

    monkeypatch.setattr(music.ytmusic, "search", fake_search)

    tracks = await music.search_music(q="query")

    assert tracks == [
        {
            "videoId": "video-1",
            "title": "Track 1",
            "artist": "Artist 1",
            "duration": "3:30",
            "thumbnail": "https://img.example/thumb=w544-h544",
        },
        {
            "videoId": "video-2",
            "title": "Track 2",
            "artist": "",
            "duration": "2:00",
            "thumbnail": "",
        },
    ]


@pytest.mark.asyncio
async def test_search_music_returns_502_when_upstream_fails(monkeypatch):
    def failing_search(query, filter=None, limit=None):
        raise RuntimeError("upstream unavailable")

    monkeypatch.setattr(music.ytmusic, "search", failing_search)

    with pytest.raises(HTTPException) as exc:
        await music.search_music(q="query")

    assert exc.value.status_code == 502


@pytest.mark.parametrize(
    "value",
    [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtube.com/watch?v=dQw4w9WgXcQ&list=PL123&t=42s&si=abc",
        "https://m.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://music.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ?si=shareToken",
        "https://www.youtube.com/shorts/dQw4w9WgXcQ",
        "https://www.youtube.com/embed/dQw4w9WgXcQ",
        "https://youtube.com/live/dQw4w9WgXcQ?si=abc",
        "youtube.com/watch?v=dQw4w9WgXcQ",
        "youtu.be/dQw4w9WgXcQ",
        "music.youtube.com/watch?v=dQw4w9WgXcQ",
        "Check this out: https://youtu.be/dQw4w9WgXcQ?si=abc, enjoy!",
        "  (https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10)  ",
    ],
)
def test_extract_video_id_supported_forms(value):
    assert music._extract_video_id(value) == "dQw4w9WgXcQ"


@pytest.mark.parametrize(
    "value",
    [
        "never gonna give you up",
        "",
        "https://www.youtube.com/playlist?list=PL1234567890",
        "https://youtube.com/playlist?list=PL1234567890&si=abc",
        "https://youtu.be/abc123",
        "https://www.youtube.com/watch?v=abcdefghijkL",
        "https://www.youtube.com/watch?v=abc$efghijk",
        "https://www.youtube.com/watch?list=PL1234567890",
        "https://example.com/watch?v=dQw4w9WgXcQ",
    ],
)
def test_extract_video_id_returns_none_for_non_video_inputs(value):
    assert music._extract_video_id(value) is None


def _sample_watch_playlist(**overrides):
    track = {
        "videoId": "dQw4w9WgXcQ",
        "title": "Never Gonna Give You Up",
        "artists": [{"name": "Rick Astley"}],
        "length": "3:34",
        "thumbnail": [
            {"width": 400, "url": "https://img.example/thumb=w400-h225"},
            {"width": 853, "url": "https://img.example/thumb=w853-h480"},
        ],
    }
    track.update(overrides)
    return {"tracks": [track], "playlistId": "RDAMVMdQw4w9WgXcQ"}


def _fake_urlopen(payload=None, error=None):
    def urlopen(request, timeout=None):
        if error is not None:
            raise error
        return io.BytesIO(json.dumps(payload).encode())

    return urlopen


OEMBED_PAYLOAD = {
    "title": "MOB PSYCHO RAP | Okay | RUSTAGE",
    "author_name": "RUSTAGE",
    "thumbnail_url": "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
}


@pytest.mark.asyncio
async def test_search_music_resolves_youtube_link(monkeypatch):
    def fake_get_watch_playlist(video_id, limit=None):
        assert video_id == "dQw4w9WgXcQ"
        assert limit == 1
        return _sample_watch_playlist()

    def forbidden(*args, **kwargs):
        raise AssertionError("should not be called for a resolved link")

    monkeypatch.setattr(music.ytmusic, "get_watch_playlist", fake_get_watch_playlist)
    monkeypatch.setattr(music.ytmusic, "search", forbidden)
    monkeypatch.setattr(music.urllib.request, "urlopen", forbidden)

    tracks = await music.search_music(
        q="Listen: https://music.youtube.com/watch?v=dQw4w9WgXcQ&list=RD123"
    )

    assert tracks == [
        {
            "videoId": "dQw4w9WgXcQ",
            "title": "Never Gonna Give You Up",
            "artist": "Rick Astley",
            "duration": "3:34",
            "thumbnail": "https://img.example/thumb=w544-h544",
        }
    ]


def test_resolve_video_handles_missing_artist_and_thumbnail(monkeypatch):
    monkeypatch.setattr(
        music.ytmusic,
        "get_watch_playlist",
        lambda video_id, limit=None: _sample_watch_playlist(
            artists=[], thumbnail=[]
        ),
    )

    track = music._resolve_video("dQw4w9WgXcQ")

    assert track["artist"] == ""
    assert track["thumbnail"] == "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg"


def test_resolve_video_falls_back_to_oembed_when_watch_playlist_fails(monkeypatch):
    def bot_checked(video_id, limit=None):
        raise RuntimeError("Sign in to confirm you're not a bot")

    requests = []

    def fake_urlopen(request, timeout=None):
        requests.append(request.full_url)
        return io.BytesIO(json.dumps(OEMBED_PAYLOAD).encode())

    monkeypatch.setattr(music.ytmusic, "get_watch_playlist", bot_checked)
    monkeypatch.setattr(music.urllib.request, "urlopen", fake_urlopen)

    track = music._resolve_video("dQw4w9WgXcQ")

    assert track == {
        "videoId": "dQw4w9WgXcQ",
        "title": "MOB PSYCHO RAP | Okay | RUSTAGE",
        "artist": "RUSTAGE",
        "duration": None,
        "thumbnail": "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
    }
    assert requests == [
        "https://www.youtube.com/oembed"
        "?url=https://www.youtube.com/watch?v=dQw4w9WgXcQ&format=json"
    ]


def test_resolve_video_falls_back_to_oembed_when_playlist_track_mismatches(monkeypatch):
    monkeypatch.setattr(
        music.ytmusic,
        "get_watch_playlist",
        lambda video_id, limit=None: _sample_watch_playlist(videoId="otherVideo1"),
    )
    monkeypatch.setattr(
        music.urllib.request, "urlopen", _fake_urlopen(payload=OEMBED_PAYLOAD)
    )

    track = music._resolve_video("dQw4w9WgXcQ")

    assert track["videoId"] == "dQw4w9WgXcQ"
    assert track["title"] == OEMBED_PAYLOAD["title"]


def test_track_from_oembed_returns_none_for_unavailable_video(monkeypatch):
    error = urllib.error.HTTPError(
        "https://www.youtube.com/oembed", 400, "Bad Request", None, None
    )
    monkeypatch.setattr(music.urllib.request, "urlopen", _fake_urlopen(error=error))

    assert music._track_from_oembed("dQw4w9WgXcQ") is None


@pytest.mark.asyncio
async def test_search_music_unavailable_video_raises_404(monkeypatch):
    def unavailable(video_id, limit=None):
        raise RuntimeError("No content returned by the server")

    error = urllib.error.HTTPError(
        "https://www.youtube.com/oembed", 400, "Bad Request", None, None
    )

    monkeypatch.setattr(music.ytmusic, "get_watch_playlist", unavailable)
    monkeypatch.setattr(music.urllib.request, "urlopen", _fake_urlopen(error=error))
    monkeypatch.setattr(
        music.ytmusic,
        "search",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("ytmusic.search should not be called")
        ),
    )

    with pytest.raises(HTTPException) as exc:
        await music.search_music(q="https://youtu.be/dQw4w9WgXcQ")

    assert exc.value.status_code == 404
    assert exc.value.detail == "Video unavailable"


@pytest.mark.asyncio
async def test_search_music_resolve_upstream_failure_raises_502(monkeypatch):
    def failing_get_watch_playlist(video_id, limit=None):
        raise RuntimeError("upstream failed")

    def failing_urlopen(request, timeout=None):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(music.ytmusic, "get_watch_playlist", failing_get_watch_playlist)
    monkeypatch.setattr(music.urllib.request, "urlopen", failing_urlopen)

    with pytest.raises(HTTPException) as exc:
        await music.search_music(q="https://youtu.be/dQw4w9WgXcQ")

    assert exc.value.status_code == 502
    assert exc.value.detail == "Music search unavailable"


@pytest.mark.asyncio
async def test_music_search_requires_auth_and_bounds_query():
    from types import SimpleNamespace
    from httpx import AsyncClient
    from httpx._transports.asgi import ASGITransport
    from app.core.deps import get_current_user
    from app.main import fastapi_app

    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        unauth = await client.get("/music/search", params={"q": "hello"})
        assert unauth.status_code == 401

        fastapi_app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id="u1")
        try:
            too_long = await client.get("/music/search", params={"q": "a" * 101})
            assert too_long.status_code == 422
        finally:
            fastapi_app.dependency_overrides.pop(get_current_user, None)
