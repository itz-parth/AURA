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
