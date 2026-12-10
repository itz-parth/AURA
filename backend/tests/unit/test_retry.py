import asyncio
import pytest
from socketio.exceptions import ConnectionRefusedError

from app.database.connection import connect_with_retry, is_transient_db_error


class _FakeConnectable:
    def __init__(self, errors):
        self.errors = list(errors)
        self.attempts = 0

    async def connect(self):
        self.attempts += 1
        if self.errors:
            raise self.errors.pop(0)
        return "connection"


def test_connect_with_retry_recovers_from_transient_errors():
    connectable = _FakeConnectable(
        [
            ConnectionRefusedError("the database system is starting up"),
            OSError("[Errno 111] Connection refused"),
        ]
    )
    result = asyncio.run(connect_with_retry(connectable, backoff=0))
    assert result == "connection"
    assert connectable.attempts == 3


def test_connect_with_retry_does_not_retry_permanent_errors():
    connectable = _FakeConnectable([RuntimeError('relation "users" does not exist')])
    with pytest.raises(RuntimeError):
        asyncio.run(connect_with_retry(connectable, backoff=0))
    assert connectable.attempts == 1


def test_connect_with_retry_gives_up_after_max_attempts():
    connectable = _FakeConnectable([ConnectionRefusedError("connection refused")] * 5)
    with pytest.raises(ConnectionRefusedError):
        asyncio.run(connect_with_retry(connectable, attempts=3, backoff=0))
    assert connectable.attempts == 3


@pytest.mark.parametrize(
    "error,expected",
    [
        (OSError("[Errno 111] Connection refused"), True),
        (RuntimeError("the database system is starting up"), True),
        (RuntimeError("cannot connect now"), True),
        (RuntimeError("temporary failure in name resolution"), True),
        (RuntimeError("password authentication failed"), False),
        (RuntimeError('relation "users" does not exist'), False),
    ],
)
def test_is_transient_db_error_classifies_errors(error, expected):
    assert is_transient_db_error(error) is expected
