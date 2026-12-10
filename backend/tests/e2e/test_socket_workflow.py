import pytest
from socketio.exceptions import ConnectionRefusedError

from app.socket.events import connect, join_room
from app.core.security import create_access_token
from app.store import new_room, save_room_if_not_exists


class _FakeSidEnv:
    def __init__(self, auth: dict | None = None):
        self.auth = auth


@pytest.mark.asyncio
async def test_socket_connect_with_valid_jwt(db_session):
    from app.socket.events import SID_USER

    token = create_access_token(data={"sub": "socket@example.com"})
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
async def test_socket_join_room_workflow(db_session):
    from app.socket.events import SID_USER, SID_ROOMS, ROOM_SIDS

    token = create_access_token(data={"sub": "joinroom@example.com"})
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
