import pytest

from app.core.security import _sanitize_ip


@pytest.mark.parametrize(
    "value,expected",
    [
        ("127.0.0.1", "127.0.0.1"),
        (" 10.0.0.1 ", "10.0.0.1"),
        ("2001:db8::1", "2001:db8::1"),
        ("not-an-ip", None),
        (None, None),
    ],
)
def test_sanitize_ip(value, expected):
    assert _sanitize_ip(value) == expected
