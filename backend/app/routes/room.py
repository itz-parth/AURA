import time
from fastapi import APIRouter, Depends, HTTPException
from app.routes.auth import get_current_user
from app.store import ROOMS, generate_code, new_room

router = APIRouter()


def _duration_to_seconds(value) -> int:
    """Normalize a track duration to seconds (int). Accepts ints, floats, or
    'MM:SS' / 'HH:MM:SS' strings. Returns 0 for anything invalid."""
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
async def create_room(current_user=Depends(get_current_user)):
    code = generate_code()
    while code in ROOMS:
        code = generate_code()
    ROOMS[code] = new_room(current_user.id)
    return {"code": code, "room": ROOMS[code]}


@router.get("/{code}")
async def get_room(code: str):
    if code not in ROOMS:
        raise HTTPException(status_code=404, detail="Room not found")
    return {"code": code, "room": ROOMS[code]}


@router.get("/{code}/state")
async def get_room_state(code: str):
    if code not in ROOMS:
        raise HTTPException(status_code=404, detail="Room not found")

    room = ROOMS[code]
    room["last_accessed"] = time.time()

    # Lazy evaluation: advance now_playing through the queue as time passes
    while room["now_playing"] is not None:
        duration = _duration_to_seconds(room["now_playing"].get("duration", 0))
        elapsed = time.time() - room["start_time"]
        if duration > 0 and elapsed >= duration:
            if room["queue"]:
                room["now_playing"] = room["queue"].pop(0)
                room["start_time"] = time.time()
            else:
                room["now_playing"] = None
        else:
            break

    if room["now_playing"] is None and room["queue"]:
        room["now_playing"] = room["queue"].pop(0)
        room["start_time"] = time.time()

    elapsed = time.time() - room["start_time"] if room["now_playing"] else 0

    return {
        "now_playing": room["now_playing"],
        "elapsed_seconds": elapsed,
        "queue": room["queue"],
        "is_playing": room.get("is_playing", False),
    }


@router.post("/{code}/queue")
async def add_to_queue(code: str, track: dict, current_user=Depends(get_current_user)):
    if code not in ROOMS:
        raise HTTPException(status_code=404, detail="Room not found")

    room = ROOMS[code]
    room["last_accessed"] = time.time()
    room["queue"].append(track)

    if room["now_playing"] is None:
        room["now_playing"] = room["queue"].pop(0)
        room["start_time"] = time.time()
        room["is_playing"] = True

    return {"now_playing": room["now_playing"], "queue": room["queue"], "is_playing": room.get("is_playing", False)}


@router.post("/{code}/next")
async def next_track(code: str, current_user=Depends(get_current_user)):
    if code not in ROOMS:
        raise HTTPException(status_code=404, detail="Room not found")

    room = ROOMS[code]
    room["last_accessed"] = time.time()

    if room["now_playing"] is not None and len(room["queue"]) == 1:
        # Skip current song and skip the last queued song too
        room["queue"] = []
        room["now_playing"] = None
        room["is_playing"] = False
    elif room["queue"]:
        room["now_playing"] = room["queue"].pop(0)
        room["start_time"] = time.time()
        room["is_playing"] = True
    else:
        room["now_playing"] = None
        room["is_playing"] = False

    return {"now_playing": room["now_playing"], "queue": room["queue"], "is_playing": room.get("is_playing", False)}
