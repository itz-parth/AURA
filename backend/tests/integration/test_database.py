import pytest
from sqlalchemy import text
from app.database.connection import engine, async_session, normalize_database_url


@pytest.mark.asyncio
async def test_engine_can_execute_simple_query():
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1


@pytest.mark.asyncio
async def test_session_can_query_users_table():
    async with async_session() as session:
        result = await session.execute(text("SELECT count(*) FROM users"))
        count = result.scalar()
        assert isinstance(count, int)


@pytest.mark.parametrize(
    "url,expect_ssl",
    [
        ("postgresql://u:p@localhost:5432/db", False),
        ("postgresql://u:p@127.0.0.1:5432/db", False),
        ("postgresql://u:p@192.168.1.10:5432/db", False),
        ("postgresql://u:p@db.example.com:5432/db", True),
        ("postgresql://u:p@ep-foo.aws.neon.tech/db?sslmode=require", True),
        ("postgresql://u:p@db.example.com:5432/db?sslmode=disable", False),
    ],
)
def test_normalize_database_url_ssl_logic(url, expect_ssl):
    _, connect_args = normalize_database_url(url)
    has_ssl = "ssl" in connect_args
    assert has_ssl == expect_ssl, f"Expected ssl={'yes' if expect_ssl else 'no'} for {url}"
