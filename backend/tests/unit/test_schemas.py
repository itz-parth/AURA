import pytest
from pydantic import ValidationError

from app.schemas.authSchema import LoginRequest, RefreshResponse, SignupRequest


def test_signup_request_valid():
    req = SignupRequest(username="alice", email="alice@example.com", password="Str0ng!Pass")
    assert req.username == "alice"
    assert req.email == "alice@example.com"
    assert req.password == "Str0ng!Pass"


def test_signup_request_email_validation():
    with pytest.raises(ValidationError):
        SignupRequest(username="alice", email="not-an-email", password="Str0ng!Pass")


def test_signup_request_requires_username():
    with pytest.raises(ValidationError):
        SignupRequest(email="alice@example.com", password="Str0ng!Pass")


def test_signup_request_requires_password():
    with pytest.raises(ValidationError):
        SignupRequest(username="alice", email="alice@example.com")


def test_login_request_valid():
    req = LoginRequest(email="alice@example.com", password="Str0ng!Pass")
    assert req.email == "alice@example.com"
    assert req.password == "Str0ng!Pass"


def test_login_request_missing_email():
    with pytest.raises(ValidationError):
        LoginRequest(password="Str0ng!Pass")


def test_login_request_invalid_email():
    with pytest.raises(ValidationError):
        LoginRequest(email="not-an-email", password="Str0ng!Pass")


def test_login_request_missing_password():
    with pytest.raises(ValidationError):
        LoginRequest(email="alice@example.com")


def test_signup_request_length_bounds():
    with pytest.raises(ValidationError):
        SignupRequest(username="a" * 51, email="alice@example.com", password="Str0ng!Pass")
    with pytest.raises(ValidationError):
        SignupRequest(username="alice", email="alice@example.com", password="short")
    with pytest.raises(ValidationError):
        SignupRequest(username="alice", email="alice@example.com", password="a" * 73)


def test_login_request_password_max_length():
    with pytest.raises(ValidationError):
        LoginRequest(email="alice@example.com", password="a" * 73)


def test_refresh_response_defaults_and_user_info():
    minimal = RefreshResponse(access_token="tok")
    assert minimal.access_token == "tok"
    assert minimal.token_type == "bearer"
    assert minimal.id is None
    assert minimal.username is None
    assert minimal.email is None

    full = RefreshResponse(
        access_token="tok",
        id="user-1",
        username="alice",
        email="alice@example.com",
    )
    assert full.id == "user-1"
    assert full.username == "alice"
    assert full.email == "alice@example.com"
