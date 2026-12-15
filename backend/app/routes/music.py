import asyncio
import re
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, HTTPException, Query
from ytmusicapi import YTMusic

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


def _format_duration(seconds) -> str | None:
    """Convert ytmusicapi lengthSeconds to M:SS or H:MM:SS."""
    if seconds is None or isinstance(seconds, bool):
        return None
    try:
        total = int(seconds)
    except (TypeError, ValueError):
        return None
    if total <= 0:
        return None
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _resolve_video(video_id: str) -> dict:
    """Resolve a YouTube video ID into the track shape used by search."""
    data = ytmusic.get_song(video_id)
    playability = data.get("playabilityStatus") or {}
    if playability.get("status") != "OK":
        raise HTTPException(
            status_code=404,
            detail=playability.get("reason") or "Video unavailable",
        )

    details = data.get("videoDetails") or {}
    artist = details.get("author") or ""
    if artist.endswith(" - Topic"):
        artist = artist[: -len(" - Topic")]
    thumbnails = (details.get("thumbnail") or {}).get("thumbnails") or []
    thumbnail = _get_high_res_thumbnail(thumbnails) or (
        f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
    )
    return {
        "videoId": video_id,
        "title": details.get("title"),
        "artist": artist,
        "duration": _format_duration(details.get("lengthSeconds")),
        "thumbnail": thumbnail,
    }


@router.get("/search")
async def search_music(q: str = Query(..., min_length=1)):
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
