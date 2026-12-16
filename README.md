# AURA

**Synchronized social listening rooms** — create or join a room, stream YouTube playback in lockstep with friends, manage a shared queue, and chat in real time.

AURA pairs a **Nexus** lobby for creating and joining 6-digit room frequencies with per-room **Sync Stages** powered by host-authoritative playback synchronization.

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
  - [REST Endpoints](#rest-endpoints)
  - [Socket.IO Events](#socketio-events)
  - [Rate Limiting](#rate-limiting)
- [Deployment](#deployment)
- [Testing & Quality](#testing--quality)
- [Project Structure](#project-structure)

---

## Features

- **Authentication & Session Security:** User registration and login backed by PostgreSQL, issuing JWT access tokens alongside HTTP-only `refresh_token` cookies with database-persisted refresh token rotation (`/auth/refresh`).
- **Protected Lobby & Stage Routes:** Authenticated routing across `/nexus` (room creation/joining) and `/stage/:code` (live listening stage).
- **Host-Authoritative Playback Sync:** The room host controls play/pause, seeking, and queue progression via `react-youtube`; guests automatically mirror the host and sync to the current elapsed timestamp upon joining.
- **Shared Queue & Music Search:** Search tracks via `/music/search` (powered by `ytmusicapi`) and queue them with automatic track progression.
- **Real-Time Chat & Presence:** Live room chat and real-time `listener_count` updates over Socket.IO.
- **Rate Limiting:** Per-IP limits on auth endpoints and per-socket limits on Socket.IO events (see [Rate Limiting](#rate-limiting)).
- **Automatic Room Eviction:** Room state stored in Redis with automatic TTL-based expiration (5 minutes of inactivity).

---

## Architecture

A single `socketio.ASGIApp` wraps the FastAPI application so REST endpoints and WebSocket connections share one port (`:8000`). Persistent user accounts and refresh sessions live in PostgreSQL, while active room state lives in **Redis** for horizontal scalability and low-latency broadcast across workers.

```mermaid
flowchart LR
    Client["React 19 Frontend\n(Vite + Socket.IO + react-youtube)"]
    ASGI["ASGI Server (:8000)\nsocketio.ASGIApp -> FastAPI"]
    PG[("PostgreSQL\nusers & sessions")]
    Redis[("Redis\nroom state, pub/sub")]
    YTM["YouTube Music\n(ytmusicapi)"]

    Client -- "REST (JWT + Refresh Cookie)" --> ASGI
    Client <-- "Socket.IO (Sync & Chat)" --> ASGI
    ASGI --> PG
    ASGI --> Redis
    ASGI --> YTM
```

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Backend** | FastAPI, Uvicorn, Python-SocketIO (ASGI), SQLAlchemy (async), Alembic |
| **Database** | PostgreSQL (`asyncpg`), Redis (`redis-py`) |
| **Auth & Security** | `python-jose` (HS256 JWT), `bcrypt`, HTTP-only refresh cookies |
| **Music Search** | `ytmusicapi` |
| **Frontend** | React 19, Vite 8, React Router 7, Tailwind CSS v4, Framer Motion, Lucide React |
| **Media & Real-Time** | `react-youtube`, `socket.io-client` |
| **Testing & Linting** | `pytest`, `pytest-asyncio`, `httpx`, Playwright, `oxlint` |
| **Containerization & CI** | Multi-stage Docker, Docker Compose, GitHub Actions |

---

## Getting Started

### Prerequisites

- **Python** 3.11+ (the Docker image ships 3.12)
- **Node.js** 20+ and **npm**
- **PostgreSQL** instance running locally or remotely
- **Redis** instance running locally or remotely
- **Docker** (optional) — only needed for the containerized test suite or the production image

### Backend Setup

```bash
cd backend
pip install -r requirements.txt
```

For running tests or linting locally, install the dev dependencies instead (they include the runtime set):

```bash
pip install -r requirements-dev.txt
```

Create a `.env` file in `backend/` (or the repository root) using the [Environment Variables](#environment-variables) below, then run database migrations and start the server:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

The API and Socket.IO server will be available at `http://localhost:8000`.

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The Vite development server will start at `http://localhost:5173` and connect to `http://localhost:8000` by default.

---

## Environment Variables

### Backend (`backend/.env` or root `.env`)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ENVIRONMENT` | No | `production` when `RENDER=true`, otherwise `development` | Set to `production` to enable fail-fast checks: strong `SECRET_KEY`, `COOKIE_SECURE=true`, and non-local `DATABASE_URL`/`REDIS_URL`. The app refuses to start if a production check fails |
| `DATABASE_URL` | Yes | `postgresql+asyncpg://postgres:postgres@localhost:5432/aura` | Async PostgreSQL connection string. Percent-encoded passwords are supported, and TLS is enabled automatically for any non-local host |
| `REDIS_URL` | No | `redis://localhost:6379/0` | Redis connection string for room state & pub/sub. Production requires a non-local host with `rediss://` (TLS) |
| `SECRET_KEY` | Yes | `change-me-in-production` | Secret key used to sign JWTs — outside development/test must be set to a random value of **at least 32 characters** |
| `COOKIE_SECURE` | No | `false` | Set to `false` for local HTTP development (`SameSite=lax`); `true` enables `Secure` and `SameSite=none`. Required in production |
| `CORS_ORIGINS` | No | `https://aura-opal-pi.vercel.app,http://localhost:5173` in development; `https://aura-opal-pi.vercel.app` in production | Comma-separated list of origins allowed by both the REST API and Socket.IO |

### Frontend (`frontend/.env.local`)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `VITE_API_BASE` | No | `http://localhost:8000` | Base URL for backend REST requests |
| `VITE_SOCKET_URL` | No | `http://localhost:8000` | Base URL for Socket.IO connection |

---

## API Reference

### REST Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/health` | Public | Health check used by the platform's uptime probes |
| `POST` | `/auth/register` | Public | Register a new user account |
| `POST` | `/auth/login` | Public | Authenticate user, return access token, and set `refresh_token` cookie |
| `POST` | `/auth/refresh` | Cookie | Rotate refresh token and issue a new JWT access token |
| `POST` | `/rooms/` | Bearer JWT | Create a new room with a 6-digit code |
| `GET` | `/rooms/{code}` | Bearer JWT | Fetch room metadata by code |
| `GET` | `/rooms/{code}/state` | Bearer JWT | Get `now_playing`, `elapsed_seconds`, `queue`, and `is_playing` |
| `POST` | `/rooms/{code}/queue` | Bearer JWT (Host) | Append a track to the room queue |
| `POST` | `/rooms/{code}/next` | Bearer JWT (Host) | Advance playback to the next queued track |
| `GET` | `/music/search?q=...` | Bearer JWT | Search YouTube Music songs via `ytmusicapi` |

Interactive API docs (`/docs`, `/redoc`, `/openapi.json`) are disabled when `IS_PRODUCTION` is true.

### Socket.IO Events

All Socket.IO connections must authenticate with a valid JWT access token passed as `auth.token` (or `auth.access_token`); connections without one are refused.

| Event | Direction | Guard | Behavior |
|-------|-----------|-------|----------|
| `connect` | Client → Server | Valid JWT | Authenticates the socket against the `users` table and rejects missing/invalid tokens or inactive users |
| `join_room` | Client → Server | Authenticated | Joins room, tracks `sid`, broadcasts `joined` and `listener_count`, and emits `playback_synced` to the joiner |
| `leave_room` | Client → Server | Authenticated | Removes the socket from its current room and emits updated `listener_count` |
| `chat_message` | Client → Server → Room | Authenticated & in room | Broadcasts chat payload (max 500 chars) to all other clients in the room |
| `sync_playback` | Client → Server → Room | Host only | Updates `now_playing`, `is_playing`, and `start_time`; emits `playback_synced` |
| `sync_queue` | Client → Server → Room | Host only | Updates `queue` and `now_playing`; emits `queue_synced` |
| `disconnect` | Client → Server | None | Removes `sid` tracking and emits updated `listener_count` |

### Rate Limiting

Limits are enforced in-process (in-memory sliding windows) and reset on restart or redeploy; they are **not shared across multiple workers or instances**.

**Auth endpoints (per client IP, rolling 60-second window):**

| Endpoint | Limit |
|----------|-------|
| `POST /auth/register` | 20 requests / 60s |
| `POST /auth/login` | 20 requests / 60s |
| `POST /auth/refresh` | 30 requests / 60s |

Exceeding a limit returns `429 Too many requests`.

**Socket.IO events (per socket ID, rolling window):**

| Event | Limit |
|-------|-------|
| `chat_message` | 10 / 5s |
| `join_room` | 15 / 5s |
| `leave_room` | 15 / 5s |
| `sync_queue` | 20 / 5s |
| `sync_playback` | 20 / 5s |
| Any other event (default) | 20 / 5s |

Room REST routes (`/rooms/...`) and `/music/search` do not currently have rate limiting.

---

## Deployment

### Backend (Render)

The schema is owned by Alembic, so migrations must run **before** the server starts. A
`GET /health` endpoint is exposed for the platform's uptime probes.

#### Option A — Docker (recommended)

Render builds the multi-stage `backend/Dockerfile` and runs the `runtime` stage, which
contains only the application code and production dependencies. The container entrypoint
binds Render's `$PORT` and optionally runs migrations:

| Setting | Value |
|---------|-------|
| Language | Docker |
| Root Directory | `backend` (the Docker build context) |
| Dockerfile Path | `Dockerfile` |
| Health Check Path | `/health` |

`runtime` is the final stage of `backend/Dockerfile`, so Render builds it by default. Docker
services can't read files outside their root directory, which is why the root directory must
be `backend`.

`RUN_MIGRATIONS` (default `true`) runs `alembic upgrade head` before starting Uvicorn. Set
`RUN_MIGRATIONS=false` if you move migrations to Render's pre-deploy command.

```bash
# Local smoke test of the production image, using the compose test services
docker compose -f docker-compose.test.yml up -d postgres redis
docker build --target runtime -t aura-backend:prod ./backend
docker run --rm -p 8000:8000 \
  -e DATABASE_URL="postgresql+asyncpg://aura:aura@host.docker.internal:5433/aura_test?sslmode=disable" \
  -e REDIS_URL="redis://host.docker.internal:6380/0" \
  -e SECRET_KEY="local-smoke-test" \
  aura-backend:prod
```

The container binds `$PORT` (default `8000`) and runs migrations before starting Uvicorn.

#### Option B — native Python runtime

| Setting | Value |
|---------|-------|
| Root Directory | repository root |
| Build Command | `cd backend && pip install -r requirements.txt` |
| Start Command | `cd backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |

Running migrations in the start command keeps the schema in sync on every deploy and
whenever a free-tier instance spins back up. Render's `preDeployCommand` is not used
because it is only available on paid plans.

Required environment variables:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string for the same database the app uses (must not be localhost in production) |
| `REDIS_URL` | Redis connection string (must use `rediss://` TLS and a non-local host in production, e.g., `rediss://default:password@host:6379/0`) |
| `SECRET_KEY` | JWT signing secret — random value of at least 32 characters (e.g., `python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `COOKIE_SECURE` | `true` in production so the refresh cookie is sent over HTTPS |
| `CORS_ORIGINS` | Comma-separated list of allowed frontend origins |

`ENVIRONMENT` is inferred automatically on Render (`RENDER=true` → `production`). The app
exits at startup with a clear error if a production safeguard fails — for example a default
or short (`<32` chars) `SECRET_KEY`, `COOKIE_SECURE` not set to `true`, a localhost
database/Redis URL, or a `REDIS_URL` that does not use `rediss://`. Environment variable
changes only take effect after a redeploy/restart.

**Horizontal scaling is now supported**: room state lives in Redis, so multiple workers
can run behind a load balancer. For Socket.IO multi-worker support, add the Redis
adapter (see `socketio.AsyncRedisManager`).

### Frontend (Vercel)

| Variable | Description |
|----------|-------------|
| `VITE_API_BASE` | Backend REST base URL, e.g. `https://aura-n3yr.onrender.com` |
| `VITE_SOCKET_URL` | Backend Socket.IO URL, e.g. `https://aura-n3yr.onrender.com` |

Vite inlines these at build time, so the deployment must be rebuilt after they change.

---

## Testing & Quality

**Backend (Pytest)**
```bash
# Fully containerized — builds the test stage, starts PostgreSQL and Redis,
# resets the test schema, and runs the suite
docker compose -f docker-compose.test.yml --profile test run --rm --build test

# Or run directly on the host against the Docker services
cd backend
pip install -r requirements-dev.txt
pytest
```

The containerized suite runs automatically in CI (`.github/workflows/ci.yml`) on every
push to `main` and on pull requests, alongside a production image build.

**Frontend (Lint, Build & Playwright E2E)**
```bash
cd frontend
npm run lint
npm run build
npx playwright test
```

---

## Project Structure

```text
AURA/
├── .github/
│   └── workflows/
│       └── ci.yml                # Container tests, image build, frontend lint/build
├── docs/                         # Docker audit report & deployment plans
├── docker-compose.test.yml       # Postgres + Redis + containerized test runner
├── backend/
│   ├── alembic/                  # Database migrations (users, sessions)
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py         # Environment & token/cookie configuration
│   │   │   ├── deps.py           # Auth dependencies & refresh cookie helpers
│   │   │   └── security.py       # Password hashing, JWT & refresh token rotation
│   │   ├── database/
│   │   │   ├── connection.py     # Async SQLAlchemy engine & session factory
│   │   │   └── redis.py          # Async Redis client & retry helper
│   │   ├── models/
│   │   │   ├── session.py        # Refresh session model
│   │   │   └── user.py           # User account model
│   │   ├── routes/
│   │   │   ├── auth.py           # /auth endpoints
│   │   │   ├── music.py          # /music/search endpoint
│   │   │   └── room.py           # /rooms endpoints
│   │   ├── schemas/
│   │   │   └── authSchema.py     # Pydantic auth schemas
│   │   ├── socket/
│   │   │   └── events.py         # Socket.IO event handlers
│   │   ├── main.py               # FastAPI + Socket.IO ASGI entrypoint & cleanup loop
│   │   └── store.py              # Redis-backed room store
│   ├── tests/                    # Backend unit & API tests
│   ├── Dockerfile                # Multi-stage base/test/runtime image
│   ├── requirements.txt          # Runtime dependencies
│   └── requirements-dev.txt      # Test dependencies (pytest, httpx)
└── frontend/
    ├── public/                   # Static assets & Nexus artwork
    ├── src/
    │   ├── components/           # UI panels & subcomponents (auth, chat, common, stage)
    │   ├── context/              # AuthContext
    │   ├── hooks/                # Custom hooks (socket, polling, YouTube player)
    │   ├── pages/                # Login, Signup, Nexus, SyncStage
    │   ├── services/             # REST API client
    │   ├── App.jsx               # Router & protected route wrapper
    │   ├── index.css             # Tailwind v4 & design tokens
    │   ├── main.jsx              # React entrypoint
    │   └── socket.js             # Socket.IO client singleton
    ├── tests/                    # Playwright E2E tests
    ├── package.json
    ├── vite.config.js
    └── vercel.json
```