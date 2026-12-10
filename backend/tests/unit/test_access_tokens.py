from datetime import timedelta

import pytest

from app.core.security import (
    InvalidTokenError,
    TokenExpiredError,
    create_access_token,
    decode_access_token,
)


def test_create_access_token_contains_sub():
    token = create_access_token(data={"sub": "user@example.com"})
    assert isinstance(token, str)
    assert len(token) > 0


def test_create_access_token_custom_expiry():
    token = create_access_token(
        data={"sub": "user@example.com"},
        expires_delta=timedelta(minutes=5),
    )
    assert isinstance(token, str)
    assert len(token) > 0


def test_decode_access_token_returns_payload():
    token = create_access_token(data={"sub": "user@example.com"})

    payload = decode_access_token(token)

    assert payload["sub"] == "user@example.com"
    assert "exp" in payload


def test_decode_access_token_rejects_invalid_token():
    with pytest.raises(InvalidTokenError):
        decode_access_token("not-a-token")


def test_decode_access_token_rejects_expired_token():
    token = create_access_token(
        data={"sub": "user@example.com"},
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(TokenExpiredError):
        decode_access_token(token)
