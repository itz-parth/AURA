import json
import random
import string
import time

from app.database.redis import redis_client, redis_retry

ROOM_KEY_PREFIX = "aura:room:"
ROOM_TTL_SECONDS = 300


def _room_key(code: str) -> str:
    return f"{ROOM_KEY_PREFIX}{code}"


def generate_code():
    return "".join(random.choices(string.digits, k=6))


def new_room(host_id, name="Frequency"):
    now = time.time()
    clean_name = (name or "").strip() or "Frequency"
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
