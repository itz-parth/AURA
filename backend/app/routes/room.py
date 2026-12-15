import time
from fastapi import APIRouter, Body, Depends, HTTPException
from app.core.deps import get_current_user
from app.store import (
    MAX_QUEUE_LENGTH,
    MAX_ROOM_NAME_LENGTH,
    elapsed_seconds,
    generate_code,
    new_room,
    reset_elapsed,
    validate_track,
    get_room as _get_room,
    save_room as _save_room,
    save_room_if_not_exists as _save_room_if_not_exists,
)

router = APIRouter()


def _duration_to_seconds(value) -> int:
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return 0
        parts = value.split(":")
        try:
            nums = [int(p) for p in parts]
        except ValueError:
            return 0
        if len(nums) == 1:
            return nums[0]
        if len(nums) == 2:
            return nums[0] * 60 + nums[1]
        if len(nums) == 3:
            return nums[0] * 3600 + nums[1] * 60 + nums[2]
    return 0


@router.post("/")
async def create_room(
    payload: dict | None = Body(default=None),
    current_user=Depends(get_current_user),
):
    raw_name = payload.get("name", "Frequency") if isinstance(payload, dict) else "Frequency"
    if raw_name is None:
        raw_name = "Frequency"
    if not isinstance(raw_name, str):
        raise HTTPException(status_code=422, detail="Room name must be a string")
    clean_name = raw_name.strip()
    if len(clean_name) > MAX_ROOM_NAME_LENGTH:
        raise HTTPException(
            status_code=422,
            detail=f"Room name must be {MAX_ROOM_NAME_LENGTH} characters or fewer",
        )
    room = new_room(current_user.id, name=clean_name)
    code = None
    for _ in range(20):
        candidate = generate_code()
        if await _save_room_if_not_exists(candidate, room):
            code = candidate
            break
    if code is None:
        raise HTTPException(status_code=503, detail="Unable to allocate room code")
    return {"code": code, "room": room}


@router.get("/{code}")
async def get_room(code: str, current_user=Depends(get_current_user)):
    room = await _get_room(code)
    if room is None:
        raise HTTPException(status_code=404, detail="Room not found")
    if str(current_user.id) != room.get("host_id"):
        safe_room = {k: v for k, v in room.items() if k != "host_id"}
        return {"code": code, "room": safe_room}
    return {"code": code, "room": room}


@router.get("/{code}/state")
async def get_room_state(code: str, current_user=Depends(get_current_user)):
    room = await _get_room(code)
    if room is None:
        raise HTTPException(status_code=404, detail="Room not found")

    room["last_accessed"] = time.time()

    while room["now_playing"] is not None and room.get("is_playing", False):
        duration = _duration_to_seconds(room["now_playing"].get("duration", 0))
        elapsed = elapsed_seconds(room)
        if duration > 0 and elapsed >= duration:
            if room["queue"]:
                room["now_playing"] = room["queue"].pop(0)
                reset_elapsed(room)
                room["is_playing"] = True
            else:
                room["now_playing"] = None
                room["is_playing"] = False
                reset_elapsed(room)
        else:
            break

    if room["now_playing"] is None and room["queue"]:
        room["now_playing"] = room["queue"].pop(0)
        reset_elapsed(room)
        room["is_playing"] = True

    await _save_room(code, room)

    elapsed = elapsed_seconds(room)

    return {
        "now_playing": room["now_playing"],
        "elapsed_seconds": elapsed,
        "queue": room["queue"],
        "is_playing": room.get("is_playing", False),
    }


@router.post("/{code}/queue")
async def add_to_queue(code: str, track: dict, current_user=Depends(get_current_user)):
    room = await _get_room(code)
    if room is None:
        raise HTTPException(status_code=404, detail="Room not found")

    if str(current_user.id) != room["host_id"]:
        raise HTTPException(status_code=403, detail="Only host can control the queue")
    if len(room.get("queue", [])) >= MAX_QUEUE_LENGTH:
        raise HTTPException(status_code=400, detail="Queue is full")
    sanitized_track = validate_track(track)
    if sanitized_track is None:
        raise HTTPException(status_code=422, detail="Invalid track payload")
    room["last_accessed"] = time.time()
    room["queue"].append(sanitized_track)

    if room["now_playing"] is None:
        room["now_playing"] = room["queue"].pop(0)
        reset_elapsed(room)
        room["is_playing"] = True

    await _save_room(code, room)

    return {"now_playing": room["now_playing"], "queue": room["queue"], "is_playing": room.get("is_playing", False)}


@router.post("/{code}/next")
async def next_track(code: str, current_user=Depends(get_current_user)):
    room = await _get_room(code)
    if room is None:
        raise HTTPException(status_code=404, detail="Room not found")

    if str(current_user.id) != room["host_id"]:
        raise HTTPException(status_code=403, detail="Only host can control the queue")
    room["last_accessed"] = time.time()

    if room["queue"]:
        room["now_playing"] = room["queue"].pop(0)
        reset_elapsed(room)
        room["is_playing"] = True
    else:
        room["now_playing"] = None
        room["is_playing"] = False
        reset_elapsed(room)

    await _save_room(code, room)

    return {"now_playing": room["now_playing"], "queue": room["queue"], "is_playing": room.get("is_playing", False)}
