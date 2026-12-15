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


def test_non_dev_environment_rejects_weak_secret_key(monkeypatch):
    import importlib
    import pytest
    import app.core.config as config

    monkeypatch.setenv("ENVIRONMENT", "staging")
    monkeypatch.setenv("SECRET_KEY", "short-key")
    try:
        with pytest.raises(RuntimeError, match="SECRET_KEY"):
            importlib.reload(config)
    finally:
        monkeypatch.delenv("ENVIRONMENT", raising=False)
        monkeypatch.delenv("SECRET_KEY", raising=False)
        importlib.reload(config)


def test_production_requires_rediss_and_excludes_localhost_cors(monkeypatch):
    import importlib
    import pytest
    import app.core.config as config

    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "a" * 32)
    monkeypatch.setenv("COOKIE_SECURE", "true")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@db.example.com:5432/aura")
    monkeypatch.setenv("REDIS_URL", "redis://redis.example.com:6379/0")
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    try:
        with pytest.raises(RuntimeError, match="rediss://"):
            importlib.reload(config)

        monkeypatch.setenv("REDIS_URL", "rediss://redis.example.com:6379/0")
        importlib.reload(config)
        assert all("localhost" not in o for o in config.CORS_ORIGINS)
    finally:
        for var in ("ENVIRONMENT", "SECRET_KEY", "COOKIE_SECURE", "DATABASE_URL", "REDIS_URL"):
            monkeypatch.delenv(var, raising=False)
        importlib.reload(config)
