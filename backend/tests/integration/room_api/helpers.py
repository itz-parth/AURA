import time

HOST_ID = "host-1"


def make_room(**overrides):
    now = time.time()
    room = {
        "host_id": HOST_ID,
        "name": "Frequency",
        "last_accessed": now,
        "start_time": now,
        "queue": [],
        "now_playing": None,
        "is_playing": False,
    }
    room.update(overrides)
    return room
