from app.core.config import (
    DATABASE_URL,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_MINUTES,
    COOKIE_SECURE,
    COOKIE_SAMESITE,
    CORS_ORIGINS,
)
from app.database.connection import normalize_database_url


def test_database_url_normalizes_to_asyncpg_scheme():
    normalized_url, _ = normalize_database_url(DATABASE_URL)
    assert normalized_url.startswith("postgresql+asyncpg://")


def test_algorithm_is_hs256():
    assert ALGORITHM == "HS256"


def test_access_token_expiry_is_positive():
    assert isinstance(ACCESS_TOKEN_EXPIRE_MINUTES, int)
    assert ACCESS_TOKEN_EXPIRE_MINUTES > 0


def test_refresh_token_expiry_is_positive():
    assert isinstance(REFRESH_TOKEN_EXPIRE_MINUTES, int)
    assert REFRESH_TOKEN_EXPIRE_MINUTES > 0


def test_cookie_samesite_matches_secure_flag():
    if COOKIE_SECURE:
        assert COOKIE_SAMESITE == "none"
    else:
        assert COOKIE_SAMESITE == "lax"


def test_cors_origins_is_nonempty_list():
    assert isinstance(CORS_ORIGINS, list)
    assert len(CORS_ORIGINS) > 0
    for origin in CORS_ORIGINS:
        assert isinstance(origin, str)
        assert origin.startswith(("http://", "https://"))
