import json
import math
import re
import secrets
import string
import time

from app.database.redis import redis_client, redis_retry

ROOM_KEY_PREFIX = "aura:room:"
ROOM_TTL_SECONDS = 300
MAX_ROOM_NAME_LENGTH = 80
MAX_QUEUE_LENGTH = 100
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def _room_key(code: str) -> str:
    return f"{ROOM_KEY_PREFIX}{code}"


def generate_code():
    return "".join(secrets.choice(string.digits) for _ in range(6))


def new_room(host_id, name="Frequency"):
    now = time.time()
    raw_name = name if isinstance(name, str) else ""
    clean_name = (raw_name.strip() or "Frequency")[:MAX_ROOM_NAME_LENGTH]
    return {
        "host_id": str(host_id),
        "name": clean_name,
        "last_accessed": now,
        "start_time": now,
        "elapsed_before_pause": 0,
        "queue": [],
        "now_playing": None,
        "is_playing": False,
    }


def validate_track(track) -> dict | None:
    """Validate and sanitize a track payload; return None if invalid."""
    if not isinstance(track, dict):
        return None
    video_id = track.get("videoId")
    if not isinstance(video_id, str) or not VIDEO_ID_RE.match(video_id):
        return None
    title = track.get("title")
    if not isinstance(title, str) or not title.strip() or len(title) > 200:
        return None

    sanitized: dict = {
        "videoId": video_id,
        "title": title.strip(),
    }

    if "artist" in track and track["artist"] is not None:
        if not isinstance(track["artist"], str) or len(track["artist"]) > 200:
            return None
        sanitized["artist"] = track["artist"].strip()

    if "duration" in track and track["duration"] is not None:
        dur = track["duration"]
        if isinstance(dur, bool):
            return None
        if isinstance(dur, str):
            if len(dur) > 20:
                return None
            sanitized["duration"] = dur.strip()
        elif isinstance(dur, (int, float)):
            if not math.isfinite(dur) or dur < 0 or dur > 86400:
                return None
            sanitized["duration"] = dur
        else:
            return None

    if "thumbnail" in track and track["thumbnail"] is not None:
        thumb = track["thumbnail"]
        if not isinstance(thumb, str) or len(thumb) > 500:
            return None
        if thumb and not thumb.startswith(("https://", "http://")):
            return None
        sanitized["thumbnail"] = thumb

    return sanitized


def elapsed_seconds(room: dict, now: float | None = None) -> float:
    """Return the current playback position, frozen while paused."""
    if room.get("now_playing") is None:
        return 0
    now = time.time() if now is None else now
    base = max(0, room.get("elapsed_before_pause", 0))
    if room.get("is_playing", False):
        return max(0, base + now - room.get("start_time", now))
    return base


def reset_elapsed(room: dict, now: float | None = None) -> None:
    """Reset the timeline for a new track."""
    room["start_time"] = time.time() if now is None else now
    room["elapsed_before_pause"] = 0


def set_elapsed(room: dict, elapsed: float, now: float | None = None) -> None:
    """Seek to a known position and start a fresh playing segment."""
    room["start_time"] = time.time() if now is None else now
    room["elapsed_before_pause"] = max(0, elapsed)


async def get_room(code: str):
    raw = await redis_retry(redis_client.get, _room_key(code))
    if raw is None:
        return None
    room = json.loads(raw)
    await redis_retry(redis_client.expire, _room_key(code), ROOM_TTL_SECONDS)
    return room


async def save_room(code: str, room: dict):
    return await redis_retry(
        redis_client.set,
        _room_key(code),
        json.dumps(room),
        ex=ROOM_TTL_SECONDS,
    )


async def save_room_if_not_exists(code: str, room: dict) -> bool:
    result = await redis_retry(
        redis_client.set,
        _room_key(code),
        json.dumps(room),
        nx=True,
        ex=ROOM_TTL_SECONDS,
    )
    return result is True
