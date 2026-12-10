import uuid

import pytest
from socketio.exceptions import ConnectionRefusedError

from app.socket.events import connect, join_room
from app.core.security import create_access_token, get_password_hash
from app.models.user import User
from app.store import new_room, save_room_if_not_exists


async def _create_user(db_session, prefix: str) -> str:
    suffix = uuid.uuid4().hex[:8]
    email = f"{prefix}-{suffix}@example.com"
    db_session.add(
        User(
            username=f"{prefix}_{suffix}",
            email=email,
            hashed_password=get_password_hash("Str0ng!Pass123"),
        )
    )
    await db_session.commit()
    return email


@pytest.mark.asyncio
async def test_socket_connect_with_valid_jwt(db_session):
    from app.socket.events import SID_USER

    email = await _create_user(db_session, "socket")
    token = create_access_token(data={"sub": email})
    sid = "socket-sid-1"

    await connect(sid, {}, {"token": token})

    assert sid in SID_USER
    assert SID_USER[sid] is not None

    SID_USER.pop(sid, None)


@pytest.mark.asyncio
async def test_socket_connect_without_token_is_rejected():
    with pytest.raises(ConnectionRefusedError):
        await connect("socket-sid-2", {}, None)


@pytest.mark.asyncio
async def test_socket_connect_with_invalid_token_is_rejected():
    with pytest.raises(ConnectionRefusedError):
        await connect("socket-sid-3", {}, {"token": "not-a-jwt"})


@pytest.mark.asyncio
async def test_socket_join_room_workflow(db_session, monkeypatch):
    from app.socket import events
    from app.socket.events import SID_USER, SID_ROOMS, ROOM_SIDS

    async def _noop(*args, **kwargs):
        return None

    monkeypatch.setattr(events.sio, "enter_room", _noop)
    monkeypatch.setattr(events.sio, "leave_room", _noop)
    monkeypatch.setattr(events.sio, "emit", _noop)

    email = await _create_user(db_session, "joinroom")
    token = create_access_token(data={"sub": email})
    sid = "socket-sid-join"
    room_code = "123456"

    await connect(sid, {}, {"token": token})
    assert SID_USER.get(sid) is not None

    room = new_room(SID_USER[sid], name="E2E Room")
    await save_room_if_not_exists(room_code, room)

    await join_room(sid, {"code": room_code})

    assert SID_ROOMS.get(sid) == room_code
    assert sid in ROOM_SIDS.get(room_code, set())

    SID_USER.pop(sid, None)
    SID_ROOMS.pop(sid, None)
    ROOM_SIDS.pop(room_code, None)
