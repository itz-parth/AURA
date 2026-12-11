import asyncio
import ipaddress
import logging
import ssl
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from app.core.config import DATABASE_URL

logger = logging.getLogger(__name__)

# Managed Postgres providers (Neon, Aiven, Supabase) suspend idle databases.
# When the app wakes up, the first connection can hit a database that is still
# starting up, so connections retry transient failures before giving up.
CONNECT_ATTEMPTS = 10
CONNECT_BACKOFF_SECONDS = 5
CONNECT_BACKOFF_MAX_SECONDS = 30

_TRANSIENT_ERROR_MARKERS = (
    "cannotconnectnow",
    "cannot connect now",
    "starting up",
    "database system is",
    "too many connections",
    "connection refused",
    "connectionrefused",
    "connection reset",
    "server closed the connection",
    "terminating connection",
    "connection does not exist",
    "connect call failed",
    "could not connect",
    "name or service not known",
    "temporary failure in name resolution",
    "getaddrinfo",
    "timeout",
    "timed out",
)


def is_transient_db_error(error: BaseException) -> bool:
    """Best-effort detection of database errors that are worth retrying.

    Connection failures reach the caller wrapped in several different exception
    classes depending on where they happened, so the check is based on the
    error text rather than on a single exception type.
    """
    orig = getattr(error, "orig", None)
    message = " ".join(
        [type(orig).__name__ if orig is not None else "", str(error)]
    ).lower()
    if any(marker in message for marker in ("password", "authentication failed")):
        return False
    return any(marker in message for marker in _TRANSIENT_ERROR_MARKERS)


async def connect_with_retry(
    connectable,
    attempts: int = CONNECT_ATTEMPTS,
    backoff: float = CONNECT_BACKOFF_SECONDS,
    max_backoff: float = CONNECT_BACKOFF_MAX_SECONDS,
):
    """Connect to the database, retrying transient startup failures."""
    delay = backoff
    for attempt in range(1, attempts + 1):
        try:
            return await connectable.connect()
        except Exception as e:
            if attempt == attempts or not is_transient_db_error(e):
                raise
            logger.warning(
                f"Database not ready (attempt {attempt}/{attempts}): {e}. "
                f"Retrying in {delay}s"
            )
            await asyncio.sleep(delay)
            delay = min(delay * 2, max_backoff)


def _is_local_host(hostname: str) -> bool:
    """True when the host points at this machine or a private network."""
    if not hostname:
        return True
    if hostname in {"localhost", "host.docker.internal"}:
        return True
    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        return False
    return ip.is_loopback or ip.is_private


def normalize_database_url(raw_url: str) -> tuple[str, dict]:
    """Normalize a PostgreSQL URL for asyncpg and build SSL connect_args."""
    url = raw_url
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query))
    sslmode = query.pop("sslmode", None)
    query.pop("channel_binding", None)
    clean_url = urlunparse(parsed._replace(query=urlencode(query)))

    connect_args: dict = {}
    hostname = (parsed.hostname or "").lower()
    # Managed providers require TLS, so anything that is not local gets an SSL
    # context unless the connection string explicitly opts out.
    requires_ssl = sslmode != "disable" and not _is_local_host(hostname)
    if requires_ssl:
        connect_args["ssl"] = ssl.create_default_context()

    return clean_url, connect_args


clean_database_url, connect_args = normalize_database_url(DATABASE_URL)

engine = create_async_engine(
    clean_database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
)
async_session = async_sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


async def get_db():
    async with async_session() as session:
        yield session


async def close_db() -> None:
    await engine.dispose()
