import pytest

from app.socket import events


@pytest.mark.asyncio
async def test_chat_message_emits_to_room(emitted):
    events.SID_ROOMS["sid-1"] = "123456"
    events.SID_USER["sid-1"] = "user-1"

    await events.chat_message("sid-1", {"text": "hello"})

    assert len(emitted) == 1
    call = emitted[0]
    assert call["event"] == "chat_message"
    assert call["data"] == {"text": "hello", "user_id": "user-1"}
    assert call["room"] == "123456"
    assert call["skip_sid"] == "sid-1"


@pytest.mark.asyncio
async def test_chat_message_is_ignored_when_not_joined(emitted):
    await events.chat_message("sid-1", {"text": "hello"})

    assert emitted == []


@pytest.mark.asyncio
async def test_disconnect_removes_room_and_user_state(emitted):
    events.SID_ROOMS["sid-1"] = "123456"
    events.ROOM_SIDS["123456"] = {"sid-1", "sid-2"}
    events.SID_USER["sid-1"] = "user-1"

    await events.disconnect("sid-1")

    assert "sid-1" not in events.SID_ROOMS
    assert "sid-1" not in events.SID_USER
    assert events.ROOM_SIDS["123456"] == {"sid-2"}
    assert emitted[0]["event"] == "listener_count"
    assert emitted[0]["data"] == {"count": 1}
    assert emitted[0]["room"] == "123456"


@pytest.mark.asyncio
async def test_disconnect_removes_empty_room(emitted):
    events.SID_ROOMS["sid-1"] = "123456"
    events.ROOM_SIDS["123456"] = {"sid-1"}

    await events.disconnect("sid-1")

    assert "123456" not in events.ROOM_SIDS
    assert emitted[0]["data"] == {"count": 0}
