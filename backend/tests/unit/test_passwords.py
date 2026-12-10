from app.core.security import get_password_hash, verify_password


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
