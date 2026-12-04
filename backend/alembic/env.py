import asyncio
import os
from logging.config import fileConfig

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context
from sqlalchemy.pool import NullPool

from app.database.connection import Base, connect_with_retry, normalize_database_url
import app.models.user  # noqa: F401
import app.models.session  # noqa: F401

load_dotenv()

config = context.config

# Override URL from environment (.env) if available.
# Percent signs are escaped because ConfigParser performs interpolation on
# values, and a percent-encoded password (common on managed Postgres providers)
# would otherwise raise "invalid interpolation syntax".
env_url = os.getenv("DATABASE_URL")
if env_url:
    config.set_main_option("sqlalchemy.url", env_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    url, _ = normalize_database_url(url)
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    url = config.get_main_option("sqlalchemy.url")
    url, connect_args = normalize_database_url(url)
    connectable = create_async_engine(
        url,
        poolclass=NullPool,
        connect_args=connect_args,
    )

    async def run_async_migrations():
        connection = await connect_with_retry(connectable)
        try:
            await connection.run_sync(do_run_migrations)
        finally:
            await connection.close()
            await connectable.dispose()

    def do_run_migrations(sync_connection):
        context.configure(connection=sync_connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
