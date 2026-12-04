import re

from fastapi import APIRouter, Query
from ytmusicapi import YTMusic

ytmusic = YTMusic()

router = APIRouter()


def _get_high_res_thumbnail(thumbnails: list[dict] | None) -> str:
    """Select the largest thumbnail and upscale YouTube Music CDN dimensions."""
    if not thumbnails:
        return ""
    best = max(thumbnails, key=lambda t: t.get("width", 0))
    url = best.get("url", "")
    if not url:
        return ""
    return re.sub(r"=w\d+-h\d+", "=w544-h544", url)


@router.get("/search")
async def search_music(q: str = Query(..., min_length=1)):
    results = ytmusic.search(q, filter="songs", limit=10)
    tracks = []
    for item in results:
        tracks.append(
            {
                "videoId": item.get("videoId"),
                "title": item.get("title"),
                "artist": item.get("artists", [{}])[0].get("name")
                if item.get("artists")
                else "",
                "duration": item.get("duration"),
                "thumbnail": _get_high_res_thumbnail(item.get("thumbnails")),
            }
        )
    return tracks
