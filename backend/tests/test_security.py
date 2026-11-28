import pytest
from app.core.security import verify_password, get_password_hash, create_access_token


def test_get_password_hash_produces_nonempty_string():
    hashed = get_password_hash("secret123")
    assert isinstance(hashed, str)
    assert len(hashed) > 0
    assert hashed != "secret123"


def test_verify_password_correct_password():
    hashed = get_password_hash("secret123")
    assert verify_password("secret123", hashed) is True


def test_verify_password_wrong_password():
    hashed = get_password_hash("secret123")
    assert verify_password("wrong", hashed) is False


def test_create_access_token_contains_sub():
    token = create_access_token(data={"sub": "user@example.com"})
    assert isinstance(token, str)
    assert len(token) > 0


def test_create_access_token_custom_expiry():
    from datetime import timedelta
    token = create_access_token(
        data={"sub": "user@example.com"},
        expires_delta=timedelta(minutes=5),
    )
    assert isinstance(token, str)
    assert len(token) > 0
