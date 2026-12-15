from collections import deque
import logging
import math
import time
import uuid
import socketio
from socketio.exceptions import ConnectionRefusedError
from app.store import (
    MAX_QUEUE_LENGTH,
    elapsed_seconds,
    get_room as _get_room,
    reset_elapsed,
    save_room as _save_room,
    set_elapsed,
    validate_track,
)
from app.database.connection import async_session
from app.models.user import User
from app.core.config import CORS_ORIGINS
from app.core.security import decode_access_token, InvalidTokenError, TokenExpiredError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins=CORS_ORIGINS)

SID_ROOMS: dict[str, str] = {}
ROOM_SIDS: dict[str, set[str]] = {}
SID_USER: dict[str, str] = {}
SID_USERNAME: dict[str, str] = {}
SID_EVENT_TIMESTAMPS: dict[str, dict[str, deque[float]]] = {}

MAX_CHAT_TEXT_LENGTH = 500
RATE_LIMITS: dict[str, tuple[int, float]] = {
    "chat_message": (10, 5.0),
    "join_room": (15, 5.0),
    "leave_room": (15, 5.0),
    "sync_queue": (20, 5.0),
    "sync_playback": (20, 5.0),
}


def _allow_event(sid: str, event_name: str, now: float | None = None) -> bool:
    """Enforce a lightweight per-SID sliding-window rate limit."""
    limit, window = RATE_LIMITS.get(event_name, (20, 5.0))
    ts = time.monotonic() if now is None else now
    bucket = SID_EVENT_TIMESTAMPS.setdefault(sid, {}).setdefault(event_name, deque())
    cutoff = ts - window
    while bucket and bucket[0] <= cutoff:
        bucket.popleft()
    if len(bucket) >= limit:
        return False
    bucket.append(ts)
    return True


async def _emit_listener_count(code: str) -> None:
    count = len(ROOM_SIDS.get(code, ()))
    await sio.emit("listener_count", {"count": count}, room=code)


async def _remove_sid_from_room(sid: str, *, leave_sio: bool = True) -> str | None:
    code = SID_ROOMS.pop(sid, None)
    if not code:
        return None
    if leave_sio:
        await sio.leave_room(sid, code)
    sids = ROOM_SIDS.get(code)
    if sids is not None:
        sids.discard(sid)
        if not sids:
            ROOM_SIDS.pop(code, None)
    await _emit_listener_count(code)
    return code


async def _get_host_room(sid: str) -> dict | None:
    code = SID_ROOMS.get(sid)
    user_id = SID_USER.get(sid)
    room = await _get_room(code) if code else None
    if not room or user_id != room.get("host_id"):
        return None
    return room


@sio.event
async def connect(sid, environ, auth=None):
    """Authenticate an incoming Socket.IO connection.

    `auth` defaults to None on purpose: python-socketio invokes this handler
    without the argument when the client sends an empty auth payload, and only
    retries with None after a TypeError. Making it optional keeps the handler
    from being called twice and stops the TypeError from being raised.
    """
    token = None
    if auth and isinstance(auth, dict):
        token = auth.get("token") or auth.get("access_token")

    if not token:
        logger.warning("Socket connection rejected: no token provided")
        raise ConnectionRefusedError("Authentication required")

    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise InvalidTokenError("Token missing subject")
    except (InvalidTokenError, TokenExpiredError) as e:
        logger.warning(f"Socket connection rejected: {e}")
        raise ConnectionRefusedError("Invalid or expired token")

    user = None
    try:
        async with async_session() as session:
            result = await session.execute(select(User).where(User.email == user_id))
            user = result.scalar_one_or_none()
    except SQLAlchemyError as e:
        logger.error(f"Socket connection rejected: database unavailable ({e})")
        raise ConnectionRefusedError("Database unavailable")

    if not user or not getattr(user, "is_active", True):
        logger.warning("Socket connection rejected: user not found or inactive")
        raise ConnectionRefusedError("Invalid or expired token")

    user_id = str(user.id)
    SID_USER[sid] = user_id
    SID_USERNAME[sid] = user.username
    logger.info(f"Socket authenticated: {sid} (user: {user_id})")


@sio.event
async def disconnect(sid):
    await _remove_sid_from_room(sid, leave_sio=False)
    SID_USER.pop(sid, None)
    SID_USERNAME.pop(sid, None)
    SID_EVENT_TIMESTAMPS.pop(sid, None)
    logger.info(f"Socket disconnected: {sid}")


@sio.event
async def leave_room(sid, data=None):
    if not _allow_event(sid, "leave_room"):
        return
    await _remove_sid_from_room(sid, leave_sio=True)


async def _lookup_username(sid: str, user_id: str) -> str:
    cached = SID_USERNAME.get(sid)
    if cached:
        return cached
    try:
        parsed_id = uuid.UUID(user_id)
    except ValueError:
        return "Someone"
    try:
        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == parsed_id))
            user = result.scalar_one_or_none()
            if user:
                SID_USERNAME[sid] = user.username
                return user.username
    except SQLAlchemyError as e:
        logger.warning(f"Failed to look up username for {user_id}: {e}")
    return "Someone"


@sio.event
async def join_room(sid, data):
    if not _allow_event(sid, "join_room"):
        return
    code = data.get("code") if isinstance(data, dict) else None
    if not code:
        return

    user_id = SID_USER.get(sid)
    if not user_id:
        await sio.emit("error", {"message": "Not authenticated"}, room=sid)
        return

    room = await _get_room(code)
    if room is None:
        await sio.emit("error", {"message": "Room not found"}, room=sid)
        return

    prev_code = SID_ROOMS.get(sid)
    already_in_room = prev_code == code
    if prev_code and not already_in_room:
        await _remove_sid_from_room(sid, leave_sio=True)

    if not already_in_room:
        await sio.enter_room(sid, code)
        SID_ROOMS[sid] = code
        ROOM_SIDS.setdefault(code, set()).add(sid)

    room["last_accessed"] = time.time()
    await _save_room(code, room)

    if not already_in_room:
        username = await _lookup_username(sid, user_id)
        await sio.emit(
            "joined",
            {"code": code, "user_id": user_id, "username": username},
            room=code,
        )
        await _emit_listener_count(code)

    # Send current playback state to the new joiner so they sync immediately
    if room.get("now_playing") is not None:
        elapsed = elapsed_seconds(room)
        await sio.emit(
            "playback_synced",
            {
                "code": code,
                "user_id": user_id,
                "now_playing": room.get("now_playing"),
                "is_playing": room.get("is_playing", False),
                "elapsed_seconds": elapsed,
            },
            room=sid,
        )


@sio.event
async def chat_message(sid, data):
    if not isinstance(data, dict) or not _allow_event(sid, "chat_message"):
        return
    code = SID_ROOMS.get(sid)
    user_id = SID_USER.get(sid)
    if not code or not user_id:
        return
    text = data.get("text")
    if not isinstance(text, str):
        return
    clean_text = text.strip()
    if not clean_text:
        return
    clean_text = clean_text[:MAX_CHAT_TEXT_LENGTH]

    payload: dict = {
        "text": clean_text,
        "user_id": user_id,
    }
    if isinstance(data.get("timestamp"), str):
        payload["timestamp"] = data["timestamp"][:32]
    username = SID_USERNAME.get(sid)
    if username:
        payload["user"] = username
        payload["username"] = username

    await sio.emit("chat_message", payload, room=code, skip_sid=sid)


@sio.event
async def sync_queue(sid, data):
    if not isinstance(data, dict) or not _allow_event(sid, "sync_queue"):
        return
    room = await _get_host_room(sid)
    if not room:
        return

    if "queue" in data:
        raw_queue = data["queue"]
        if not isinstance(raw_queue, list) or len(raw_queue) > MAX_QUEUE_LENGTH:
            return
        validated_queue = []
        for item in raw_queue:
            sanitized = validate_track(item)
            if sanitized is None:
                return
            validated_queue.append(sanitized)
        new_queue = validated_queue
    else:
        new_queue = room.get("queue", [])

    prev_now_playing = room.get("now_playing")
    if "now_playing" in data:
        raw_np = data["now_playing"]
        if raw_np is None:
            new_now_playing = None
        else:
            new_now_playing = validate_track(raw_np)
            if new_now_playing is None:
                return
    else:
        new_now_playing = prev_now_playing

    now = time.time()
    room["queue"] = new_queue
    prev_id = prev_now_playing.get("videoId") if isinstance(prev_now_playing, dict) else None
    new_id = new_now_playing.get("videoId") if isinstance(new_now_playing, dict) else None
    is_new_track = new_now_playing is not None and (
        prev_now_playing is None or new_id != prev_id
    )
    room["now_playing"] = new_now_playing

    if new_now_playing is None:
        room["is_playing"] = False
        reset_elapsed(room, now)
    elif is_new_track:
        reset_elapsed(room, now)
        explicit = data.get("is_playing")
        room["is_playing"] = False if explicit is False else True
    else:
        explicit = data.get("is_playing")
        if explicit is not None:
            if explicit and not room.get("is_playing", False):
                room["start_time"] = now
                room["is_playing"] = True
            elif not explicit and room.get("is_playing", False):
                room["elapsed_before_pause"] = elapsed_seconds(room, now)
                room["is_playing"] = False

    await _save_room(SID_ROOMS[sid], room)
    await sio.emit(
        "queue_synced",
        {
            "queue": room["queue"],
            "now_playing": room["now_playing"],
            "is_playing": room["is_playing"],
            "elapsed_seconds": elapsed_seconds(room),
        },
        room=SID_ROOMS[sid],
    )


@sio.event
async def sync_playback(sid, data):
    if not isinstance(data, dict) or not _allow_event(sid, "sync_playback"):
        return
    room = await _get_host_room(sid)
    if not room:
        return

    prev_now_playing = room.get("now_playing")
    if "now_playing" in data:
        raw_np = data["now_playing"]
        if raw_np is None:
            new_now_playing = None
        else:
            new_now_playing = validate_track(raw_np)
            if new_now_playing is None:
                return
    else:
        new_now_playing = prev_now_playing

    provided_elapsed = data.get("elapsed_seconds")
    if provided_elapsed is not None:
        if (
            isinstance(provided_elapsed, bool)
            or not isinstance(provided_elapsed, (int, float))
            or not math.isfinite(provided_elapsed)
            or provided_elapsed < 0
            or provided_elapsed > 86400
        ):
            return

    now = time.time()
    user_id = SID_USER.get(sid)
    prev_id = prev_now_playing.get("videoId") if isinstance(prev_now_playing, dict) else None
    new_id = new_now_playing.get("videoId") if isinstance(new_now_playing, dict) else None
    is_new_track = new_now_playing is not None and (
        prev_now_playing is None or new_id != prev_id
    )
    room["now_playing"] = new_now_playing
    playing = bool(data.get("is_playing", room.get("is_playing", False)))

    if new_now_playing is None:
        room["is_playing"] = False
        reset_elapsed(room, now)
    elif is_new_track:
        set_elapsed(room, provided_elapsed if provided_elapsed is not None else 0, now)
        room["is_playing"] = playing
    elif provided_elapsed is not None:
        set_elapsed(room, provided_elapsed, now)
        room["is_playing"] = playing
    else:
        if playing and not room.get("is_playing", False):
            room["start_time"] = now
        elif not playing and room.get("is_playing", False):
            room["elapsed_before_pause"] = elapsed_seconds(room, now)
        room["is_playing"] = playing

    await _save_room(SID_ROOMS[sid], room)
    await sio.emit(
        "playback_synced",
        {
            "code": SID_ROOMS[sid],
            "user_id": user_id,
            "now_playing": room["now_playing"],
            "is_playing": room["is_playing"],
            "elapsed_seconds": elapsed_seconds(room),
        },
        room=SID_ROOMS[sid],
    )
