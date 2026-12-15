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


@pytest.mark.asyncio
async def test_chat_message_sanitizes_spoofed_fields_and_bounds_text(emitted):
    events.SID_ROOMS["sid-1"] = "123456"
    events.SID_USER["sid-1"] = "user-1"
    events.SID_USERNAME["sid-1"] = "real_alice"

    await events.chat_message(
        "sid-1",
        {
            "text": "x" * 700,
            "user": "spoofed_admin",
            "username": "spoofed_admin",
            "system": True,
        },
    )

    assert len(emitted) == 1
    data = emitted[0]["data"]
    assert data["user"] == "real_alice"
    assert data["username"] == "real_alice"
    assert "system" not in data
    assert len(data["text"]) == events.MAX_CHAT_TEXT_LENGTH


@pytest.mark.asyncio
async def test_chat_message_ignores_non_dict_and_rate_limits(emitted):
    events.SID_ROOMS["sid-1"] = "123456"
    events.SID_USER["sid-1"] = "user-1"

    await events.chat_message("sid-1", "not-a-dict")
    assert emitted == []

    for _ in range(15):
        await events.chat_message("sid-1", {"text": "hi"})
    assert len(emitted) == 10
