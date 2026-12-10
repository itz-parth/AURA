import pytest

from app.store import (
    ROOM_KEY_PREFIX,
    ROOM_TTL_SECONDS,
    generate_code,
    new_room,
    get_room,
    save_room,
    save_room_if_not_exists,
)


@pytest.mark.asyncio
async def test_save_and_get_room_roundtrip(redis_conn):
    code = generate_code()
    room = new_room("user-123", name="Integration Room")

    saved = await save_room(code, room)
    assert saved is True

    fetched = await get_room(code)
    assert fetched is not None
    assert fetched["name"] == "Integration Room"
    assert fetched["host_id"] == "user-123"


@pytest.mark.asyncio
async def test_get_room_returns_none_for_missing(redis_conn):
    fetched = await get_room("000000")
    assert fetched is None


@pytest.mark.asyncio
async def test_save_room_if_not_exists_nx_semantics(redis_conn):
    code = generate_code()
    room1 = new_room("user-1", name="First")
    room2 = new_room("user-2", name="Second")

    first_wins = await save_room_if_not_exists(code, room1)
    second_loses = await save_room_if_not_exists(code, room2)

    assert first_wins is True
    assert second_loses is False

    fetched = await get_room(code)
    assert fetched["name"] == "First"


@pytest.mark.asyncio
async def test_room_has_ttl(redis_conn):
    code = generate_code()
    room = new_room("user-123")

    await save_room(code, room)
    await get_room(code)

    ttl = await redis_conn.ttl(f"{ROOM_KEY_PREFIX}{code}")
    assert 0 < ttl <= ROOM_TTL_SECONDS
