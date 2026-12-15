import time

import pytest

from app.socket import events


@pytest.fixture(autouse=True)
def reset_socket_state():
    events.SID_ROOMS.clear()
    events.ROOM_SIDS.clear()
    events.SID_USER.clear()
    events.SID_USERNAME.clear()
    events.SID_EVENT_TIMESTAMPS.clear()
    yield
    events.SID_ROOMS.clear()
    events.ROOM_SIDS.clear()
    events.SID_USER.clear()
    events.SID_USERNAME.clear()
    events.SID_EVENT_TIMESTAMPS.clear()


@pytest.fixture
def emitted(monkeypatch):
    calls = []

    async def fake_emit(event, data=None, room=None, **kwargs):
        calls.append({"event": event, "data": data, "room": room, **kwargs})

    monkeypatch.setattr(events.sio, "emit", fake_emit)
    return calls


@pytest.fixture
def room_factory():
    def make_room(**overrides):
        now = time.time()
        room = {
            "host_id": "user-1",
            "name": "Frequency",
            "last_accessed": now,
            "start_time": now,
            "queue": [],
            "now_playing": None,
            "is_playing": False,
        }
        room.update(overrides)
        return room

    return make_room
