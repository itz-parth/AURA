import random
import string
import time

ROOMS = {}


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
        "queue": [],
        "now_playing": None,
        "is_playing": False,
    }
