import pytest

from app.socket import events


@pytest.mark.asyncio
async def test_join_room_without_code_is_noop(emitted):
    await events.join_room("sid-1", {})

    assert events.SID_ROOMS == {}
    assert emitted == []


@pytest.mark.asyncio
async def test_join_room_without_auth_emits_error(emitted):
    await events.join_room("sid-1", {"code": "123456"})

    assert emitted == [
        {
            "event": "error",
            "data": {"message": "Not authenticated"},
            "room": "sid-1",
        }
    ]


@pytest.mark.asyncio
async def test_join_room_non_dict_data_is_noop(emitted):
    await events.join_room("sid-1", None)

    assert events.SID_ROOMS == {}
    assert emitted == []


@pytest.mark.asyncio
async def test_join_room_missing_room_emits_error_without_joining(emitted, monkeypatch):
    events.SID_USER["sid-1"] = "user-1"

    async def get_room(code):
        return None

    async def fail_enter_room(*args, **kwargs):
        raise AssertionError("should not enter missing room")

    monkeypatch.setattr(events, "_get_room", get_room)
    monkeypatch.setattr(events.sio, "enter_room", fail_enter_room)

    await events.join_room("sid-1", {"code": "999999"})

    assert events.SID_ROOMS == {}
    assert events.ROOM_SIDS == {}
    assert emitted == [
        {
            "event": "error",
            "data": {"message": "Room not found"},
            "room": "sid-1",
        }
    ]


@pytest.mark.asyncio
async def test_join_room_same_room_does_not_reannounce(emitted, monkeypatch, room_factory):
    events.SID_USER["sid-1"] = "user-1"
    events.SID_USERNAME["sid-1"] = "alice"
    room = room_factory()

    async def get_room(code):
        return room

    async def save_room(code, r):
        return True

    async def noop(*args, **kwargs):
        return None

    monkeypatch.setattr(events, "_get_room", get_room)
    monkeypatch.setattr(events, "_save_room", save_room)
    monkeypatch.setattr(events.sio, "enter_room", noop)

    await events.join_room("sid-1", {"code": "123456"})
    assert [e["event"] for e in emitted] == ["joined", "listener_count"]
    assert emitted[0]["data"]["username"] == "alice"

    emitted.clear()
    await events.join_room("sid-1", {"code": "123456"})
    assert emitted == []


@pytest.mark.asyncio
async def test_join_room_switch_cleans_up_empty_previous_room(
    emitted, monkeypatch, room_factory
):
    events.SID_USER["sid-1"] = "user-1"
    events.SID_USERNAME["sid-1"] = "alice"
    events.SID_ROOMS["sid-1"] = "111111"
    events.ROOM_SIDS["111111"] = {"sid-1"}
    room = room_factory()

    async def get_room(code):
        return room

    async def save_room(code, r):
        return True

    async def noop(*args, **kwargs):
        return None

    monkeypatch.setattr(events, "_get_room", get_room)
    monkeypatch.setattr(events, "_save_room", save_room)
    monkeypatch.setattr(events.sio, "enter_room", noop)
    monkeypatch.setattr(events.sio, "leave_room", noop)

    await events.join_room("sid-1", {"code": "222222"})

    assert "111111" not in events.ROOM_SIDS
    assert events.SID_ROOMS["sid-1"] == "222222"
    assert events.ROOM_SIDS["222222"] == {"sid-1"}


@pytest.mark.asyncio
async def test_leave_room_removes_sid_and_emits_listener_count(emitted, monkeypatch):
    events.SID_ROOMS["sid-1"] = "123456"
    events.ROOM_SIDS["123456"] = {"sid-1", "sid-2"}
    left = []

    async def fake_leave(sid, code):
        left.append((sid, code))

    monkeypatch.setattr(events.sio, "leave_room", fake_leave)

    await events.leave_room("sid-1", {"code": "123456"})

    assert left == [("sid-1", "123456")]
    assert "sid-1" not in events.SID_ROOMS
    assert events.ROOM_SIDS["123456"] == {"sid-2"}
    assert emitted == [
        {
            "event": "listener_count",
            "data": {"count": 1},
            "room": "123456",
        }
    ]
