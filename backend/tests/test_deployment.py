"""Regression tests for the production deployment fixes.

These cover the failures seen on Render: a missing root route, the Socket.IO
connect handler being called without an `auth` argument, rejected connections
raising the wrong exception type, and Alembic choking on percent-encoded
database passwords.
"""
import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from socketio.exceptions import ConnectionRefusedError

from app.database.connection import (
    connect_with_retry,
    is_transient_db_error,
    normalize_database_url,
)
from app.main import fastapi_app
from app.socket.events import connect

client = TestClient(fastapi_app)

BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_health_endpoint_answers_get_and_head():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

    assert client.head("/").status_code == 200


def test_connect_handler_accepts_missing_auth_argument():
    """python-socketio calls the connect handler without `auth` when the
    client sends an empty auth payload, then retries with None."""
    with pytest.raises(ConnectionRefusedError):
        asyncio.run(connect("test-sid", {}))


def test_connect_handler_rejects_empty_auth_payload():
    with pytest.raises(ConnectionRefusedError):
        asyncio.run(connect("test-sid", {}, {}))


def test_connect_handler_rejects_invalid_token():
    with pytest.raises(ConnectionRefusedError):
        asyncio.run(connect("test-sid", {}, {"token": "not-a-jwt"}))


def test_connect_handler_raises_socketio_connection_refused_error():
    """The server only turns socketio's ConnectionRefusedError into a clean
    CONNECT_ERROR packet; the builtin one escapes as an unhandled error."""
    with pytest.raises(ConnectionRefusedError) as exc_info:
        asyncio.run(connect("test-sid", {}))
    assert exc_info.value.error_args["message"] == "Authentication required"


def test_local_database_urls_do_not_require_ssl():
    for url in (
        "postgresql://u:p@localhost:5432/aura",
        "postgresql://u:p@127.0.0.1:5432/aura",
        "postgresql://u:p@192.168.1.10:5432/aura",
    ):
        _, connect_args = normalize_database_url(url)
        assert "ssl" not in connect_args


def test_remote_database_urls_require_ssl():
    for url in (
        "postgresql://u:p@ep-foo.us-east-2.aws.neon.tech/aura?sslmode=require",
        "postgresql://u:p@db.abc.supabase.co:5432/postgres",
        "postgresql://u:p@my-proj.aivencloud.com:5432/db?sslmode=require",
    ):
        _, connect_args = normalize_database_url(url)
        assert "ssl" in connect_args


def test_sslmode_disable_opts_out_of_ssl():
    _, connect_args = normalize_database_url(
        "postgresql://u:p@db.example.com:5432/postgres?sslmode=disable"
    )
    assert "ssl" not in connect_args


def test_alembic_accepts_percent_encoded_database_password():
    """ConfigParser interpolation must not break on percent-encoded passwords."""
    env = {
        **os.environ,
        "DATABASE_URL": "postgresql://u:p%40ss%2Fword@db.example.com:5432/aura",
    }
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "CREATE TABLE users" in result.stdout
    assert "CREATE TABLE sessions" in result.stdout


class _FakeConnectable:
    """Connectable stub that fails a given number of times before succeeding."""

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
    connectable = _FakeConnectable([RuntimeError("syntax error at or near \"users\"")])
    with pytest.raises(RuntimeError):
        asyncio.run(connect_with_retry(connectable, backoff=0))
    assert connectable.attempts == 1


def test_connect_with_retry_gives_up_after_max_attempts():
    connectable = _FakeConnectable(
        [ConnectionRefusedError("connection refused")] * 5
    )
    with pytest.raises(ConnectionRefusedError):
        asyncio.run(connect_with_retry(connectable, attempts=3, backoff=0))
    assert connectable.attempts == 3


def test_is_transient_db_error_classifies_errors():
    assert is_transient_db_error(OSError("[Errno 111] Connection refused"))
    assert is_transient_db_error(
        RuntimeError("the database system is starting up")
    )
    assert not is_transient_db_error(RuntimeError("password authentication failed"))
    assert not is_transient_db_error(RuntimeError('relation "users" does not exist'))
