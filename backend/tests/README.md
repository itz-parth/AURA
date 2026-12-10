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

```bash
# Start test services
docker-compose -f ../docker-compose.test.yml up -d

# Export test env
set -a && source ../.env.test && set +a

# Run all tests
cd backend
pytest

# Run only unit tests (no external services)
pytest tests/unit

# Run only integration tests
pytest tests/integration

# Run only E2E tests
pytest tests/e2e
```

## CI/CD

A CI job should:

1. Start PostgreSQL and Redis service containers (see `docker-compose.test.yml`).
2. Install dependencies: `pip install -r requirements.txt`
3. Run migrations: `alembic upgrade head`
4. Run tests: `pytest`

Markers: none required — `pytest-asyncio` with `asyncio_mode = auto` handles async tests automatically.
