import time
from app.store import generate_code, new_room
from app.routes.room import _duration_to_seconds


def test_generate_code_returns_six_digits():
    code = generate_code()
    assert len(code) == 6
    assert code.isdigit()


def test_new_room_defaults():
    now = time.time()
    room = new_room("user-123")
    assert room["host_id"] == "user-123"
    assert room["name"] == "Frequency"
    assert room["queue"] == []
    assert room["now_playing"] is None
    assert room["is_playing"] is False
    assert abs(room["last_accessed"] - now) < 1
    assert abs(room["start_time"] - now) < 1


def test_new_room_custom_name():
    room = new_room("user-123", name="My Room")
    assert room["name"] == "My Room"


def test_new_room_non_string_name_defaults_to_frequency():
    assert new_room("user-123", name=123)["name"] == "Frequency"
    assert new_room("user-123", name=None)["name"] == "Frequency"
    assert new_room("user-123", name={"a": 1})["name"] == "Frequency"


def test_duration_to_seconds():
    assert _duration_to_seconds(None) == 0
    assert _duration_to_seconds(0) == 0
    assert _duration_to_seconds(42) == 42
    assert _duration_to_seconds("42") == 42
    assert _duration_to_seconds("1:30") == 90
    assert _duration_to_seconds("1:30:45") == 5445
    assert _duration_to_seconds("invalid") == 0
    assert _duration_to_seconds("") == 0
