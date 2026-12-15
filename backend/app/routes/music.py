import asyncio
import json
import re
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Depends, HTTPException, Query
from ytmusicapi import YTMusic

from app.core.deps import get_current_user

ytmusic = YTMusic()

router = APIRouter()

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_YOUTUBE_URL_RE = re.compile(
    r"(?<![A-Za-z0-9.-])"
    r"(?:https?://)?(?:www\.)?(?:(?:m|music)\.)?"
    r"(?:youtube\.com|youtu\.be)/[^\s]+",
    re.IGNORECASE,
)


def _get_high_res_thumbnail(thumbnails: list[dict] | None) -> str:
    """Select the largest thumbnail and upscale YouTube Music CDN dimensions."""
    if not thumbnails:
        return ""
    best = max(thumbnails, key=lambda t: t.get("width", 0))
    url = best.get("url", "")
    if not url:
        return ""
    return re.sub(r"=w\d+-h\d+", "=w544-h544", url)


def _extract_video_id(q: str) -> str | None:
    """Extract an 11-character YouTube video ID from a link or share text."""
    if not q:
        return None
    for match in _YOUTUBE_URL_RE.finditer(q):
        candidate = match.group(0).rstrip(".,;:!?)]}'\"")
        if not candidate.lower().startswith(("http://", "https://")):
            candidate = "https://" + candidate
        parsed = urlparse(candidate)
        host = parsed.netloc.lower()
        if host.startswith("www."):
            host = host[4:]

        path_parts = [part for part in parsed.path.split("/") if part]
        if host == "youtu.be":
            if path_parts and _VIDEO_ID_RE.match(path_parts[0]):
                return path_parts[0]
            continue
        if host not in {"youtube.com", "m.youtube.com", "music.youtube.com"}:
            continue
        if not path_parts:
            continue
        head = path_parts[0]
        if head == "watch":
            values = parse_qs(parsed.query).get("v")
            if values and _VIDEO_ID_RE.match(values[0]):
                return values[0]
        elif head in {"shorts", "embed", "live"}:
            if len(path_parts) >= 2 and _VIDEO_ID_RE.match(path_parts[1]):
                return path_parts[1]
    return None


def _default_thumbnail(video_id: str) -> str:
    return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"


def _track_from_watch_playlist(video_id: str) -> dict | None:
    """Resolve via YouTube Music's browse endpoint (not bot-gated like player)."""
    playlist = ytmusic.get_watch_playlist(video_id, limit=1)
    tracks = playlist.get("tracks") or []
    if not tracks:
        return None
    item = tracks[0]
    if item.get("videoId") != video_id or not item.get("title"):
        return None
    artists = item.get("artists") or []
    artist = (artists[0].get("name") or "") if artists else ""
    return {
        "videoId": video_id,
        "title": item["title"],
        "artist": artist,
        "duration": item.get("length"),
        "thumbnail": _get_high_res_thumbnail(item.get("thumbnail"))
        or _default_thumbnail(video_id),
    }


def _track_from_oembed(video_id: str) -> dict | None:
    """Fallback metadata source via YouTube's public oEmbed endpoint."""
    url = (
        "https://www.youtube.com/oembed"
        f"?url=https://www.youtube.com/watch?v={video_id}&format=json"
    )
    request = urllib.request.Request(url, headers={"User-Agent": "AURA/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code in (400, 401, 404):
            return None
        raise
    title = data.get("title")
    if not title:
        return None
    return {
        "videoId": video_id,
        "title": title,
        "artist": data.get("author_name") or "",
        "duration": None,
        "thumbnail": data.get("thumbnail_url") or _default_thumbnail(video_id),
    }


def _resolve_video(video_id: str) -> dict:
    """Resolve a YouTube video ID into the track shape used by search."""
    try:
        track = _track_from_watch_playlist(video_id)
    except Exception:
        track = None
    if track is None:
        track = _track_from_oembed(video_id)
    if track is None:
        raise HTTPException(status_code=404, detail="Video unavailable")
    return track


@router.get("/search")
async def search_music(
    q: str = Query(..., min_length=1, max_length=100),
    current_user=Depends(get_current_user),
):
    video_id = _extract_video_id(q)
    if video_id:
        try:
            track = await asyncio.to_thread(_resolve_video, video_id)
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(status_code=502, detail="Music search unavailable")
        return [track]

    try:
        results = await asyncio.to_thread(ytmusic.search, q, filter="songs", limit=10)
    except Exception:
        raise HTTPException(status_code=502, detail="Music search unavailable")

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
