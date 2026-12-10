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
