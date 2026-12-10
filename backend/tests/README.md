# AURA Backend Tests

Test suite organized by scope:

```
tests/
├── conftest.py              # Shared fixtures (clients, DB, Redis, auth stubs)
├── pytest.ini               # Pytest configuration
├── unit/                    # No external services — fast, hermetic
│   ├── socket/              # Socket handlers (chat, join, sync)
│   ├── test_passwords.py    # bcrypt hashing and verification
│   ├── test_access_tokens.py    # JWT creation, decoding, expiry
│   ├── test_refresh_tokens.py   # Refresh-token creation and rotation
│   ├── test_refresh_token_validation.py
│   ├── test_security_helpers.py # IP sanitization
│   ├── test_config.py       # env config, CORS, cookie settings
│   ├── test_retry.py        # DB retry/backoff, transient error classification
│   ├── test_redis_retry.py  # Redis retry/backoff
│   ├── test_schemas.py      # Pydantic auth schemas
│   ├── test_store.py        # Room helpers and duration parsing
│   └── test_music.py        # Music search mapping and thumbnails
├── integration/             # Requires PostgreSQL and/or Redis
│   ├── room_api/            # Room API (create/get/state/queue/next)
│   ├── auth_api/            # Register/login/refresh against real PG
│   ├── test_app.py          # Route registration, health endpoint
│   ├── test_rooms.py        # Redis-backed room state
│   ├── test_redis_integration.py # Redis store round-trips and TTL
│   ├── test_migrations.py   # Alembic upgrade/downgrade against real PG
│   └── test_database.py     # PG connection, URL/SSL normalization
└── e2e/                     # Requires PostgreSQL + Redis — full workflows
    ├── test_auth_workflow.py    # Register → login → protected → refresh
    └── test_socket_workflow.py  # Socket.IO connect → join room
```

## Running locally

### Fully containerized (recommended)

From the repo root:

```bash
docker compose -f docker-compose.test.yml --profile test run --rm test
```

This starts PostgreSQL and Redis, builds the backend image, resets the test schema,
and runs the full suite inside the container.

### On the host against Docker services

```bash
# Start test services
docker compose -f docker-compose.test.yml up -d

# PowerShell — set the test environment explicitly
$env:DATABASE_URL = "postgresql+asyncpg://aura:aura@localhost:5433/aura_test"
$env:REDIS_URL = "redis://localhost:6380/0"
$env:SECRET_KEY = "test-secret-key-do-not-use-in-production"
$env:COOKIE_SECURE = "false"
$env:CORS_ORIGINS = "http://localhost:5173"

cd backend
python -m alembic upgrade head
python -m pytest
```

Run individual suites:

```bash
python -m pytest tests/unit        # no external services
python -m pytest tests/integration
python -m pytest tests/e2e
```

## CI/CD

A CI job should:

1. Start PostgreSQL and Redis service containers (see `docker-compose.test.yml`).
2. Build the backend test image: `docker compose -f docker-compose.test.yml --profile test build test`
3. Run the containerized suite: `docker compose -f docker-compose.test.yml --profile test run --rm test`

Markers: none required — `pytest-asyncio` with `asyncio_mode = auto` handles async tests automatically.
