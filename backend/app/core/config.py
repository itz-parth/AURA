import os

from dotenv import load_dotenv

load_dotenv()

ENVIRONMENT = os.getenv(
    "ENVIRONMENT",
    "production" if os.getenv("RENDER") == "true" else "development",
).lower()
IS_PRODUCTION = ENVIRONMENT == "production"
_IS_DEV_OR_TEST = ENVIRONMENT in ("development", "test")

_DEFAULT_DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/aura"

DATABASE_URL = os.getenv("DATABASE_URL", _DEFAULT_DATABASE_URL)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL must be set and non-empty")
if not REDIS_URL:
    raise RuntimeError("REDIS_URL must be set and non-empty")

COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
COOKIE_SAMESITE = "none" if COOKIE_SECURE else "lax"

if not _IS_DEV_OR_TEST:
    if (
        not SECRET_KEY
        or SECRET_KEY == "change-me-in-production"
        or len(SECRET_KEY) < 32
    ):
        raise RuntimeError(
            "SECRET_KEY must be set to a strong random value (>=32 chars) outside development/test"
        )

if IS_PRODUCTION:
    if not COOKIE_SECURE:
        raise RuntimeError("COOKIE_SECURE must be true in production")
    if DATABASE_URL == _DEFAULT_DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL must be set to a managed database in production"
        )
    if REDIS_URL.startswith(
        ("redis://localhost", "redis://127.0.0.1", "rediss://localhost", "rediss://127.0.0.1")
    ):
        raise RuntimeError(
            "REDIS_URL must point to a managed Redis instance in production"
        )
    if not REDIS_URL.startswith("rediss://"):
        raise RuntimeError("REDIS_URL must use rediss:// (TLS) in production")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_MINUTES = 60 * 24 * 30

_DEFAULT_CORS_ORIGINS = (
    "https://aura-opal-pi.vercel.app"
    if IS_PRODUCTION
    else "https://aura-opal-pi.vercel.app,http://localhost:5173"
)
CORS_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", _DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]
