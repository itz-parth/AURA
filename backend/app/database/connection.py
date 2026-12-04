import ssl
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from app.core.config import DATABASE_URL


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
    hostname = parsed.hostname or ""
    requires_ssl = sslmode in {"require", "verify-ca", "verify-full"} or (
        sslmode != "disable"
        and any(host in hostname for host in ("neon", "aws", "render"))
    )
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
