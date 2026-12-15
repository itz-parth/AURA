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


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        ("213", "3:33"),
        (213, "3:33"),
        ("59", "0:59"),
        ("3600", "1:00:00"),
        (3661, "1:01:01"),
        ("0", None),
        (0, None),
        ("-5", None),
        (None, None),
        ("", None),
        ("abc", None),
    ],
)
def test_format_duration_edge_cases(seconds, expected):
    assert music._format_duration(seconds) == expected


def _sample_song(**overrides):
    video_details = {
        "videoId": "dQw4w9WgXcQ",
        "title": "Rick Astley - Never Gonna Give You Up",
        "author": "Rick Astley - Topic",
        "lengthSeconds": "213",
        "thumbnail": {
            "thumbnails": [
                {"width": 100, "url": "https://img.example/thumb=w100-h100"},
                {"width": 853, "url": "https://img.example/thumb=w853-h853"},
            ]
        },
    }
    video_details.update(overrides)
    return {
        "playabilityStatus": {"status": "OK"},
        "videoDetails": video_details,
    }


@pytest.mark.asyncio
async def test_search_music_resolves_youtube_link(monkeypatch):
    def fake_get_song(video_id):
        assert video_id == "dQw4w9WgXcQ"
        return _sample_song()

    def forbidden_search(*args, **kwargs):
        raise AssertionError("ytmusic.search should not be called for a video link")

    monkeypatch.setattr(music.ytmusic, "get_song", fake_get_song)
    monkeypatch.setattr(music.ytmusic, "search", forbidden_search)

    tracks = await music.search_music(
        q="Listen: https://music.youtube.com/watch?v=dQw4w9WgXcQ&list=RD123"
    )

    assert tracks == [
        {
            "videoId": "dQw4w9WgXcQ",
            "title": "Rick Astley - Never Gonna Give You Up",
            "artist": "Rick Astley",
            "duration": "3:33",
            "thumbnail": "https://img.example/thumb=w544-h544",
        }
    ]


def test_resolve_video_falls_back_to_default_thumbnail(monkeypatch):
    monkeypatch.setattr(
        music.ytmusic,
        "get_song",
        lambda video_id: _sample_song(
            author="Plain Artist", lengthSeconds="0", thumbnail={"thumbnails": []}
        ),
    )

    track = music._resolve_video("dQw4w9WgXcQ")

    assert track["artist"] == "Plain Artist"
    assert track["duration"] is None
    assert track["thumbnail"] == "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg"


@pytest.mark.asyncio
async def test_search_music_unavailable_video_raises_404(monkeypatch):
    monkeypatch.setattr(
        music.ytmusic,
        "get_song",
        lambda video_id: {
            "playabilityStatus": {
                "status": "ERROR",
                "reason": "This video is unavailable",
            },
            "videoDetails": {},
        },
    )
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
    assert exc.value.detail == "This video is unavailable"


@pytest.mark.asyncio
async def test_search_music_resolve_upstream_failure_raises_502(monkeypatch):
    def failing_get_song(video_id):
        raise RuntimeError("upstream failed")

    monkeypatch.setattr(music.ytmusic, "get_song", failing_get_song)

    with pytest.raises(HTTPException) as exc:
        await music.search_music(q="https://youtu.be/dQw4w9WgXcQ")

    assert exc.value.status_code == 502
    assert exc.value.detail == "Music search unavailable"
