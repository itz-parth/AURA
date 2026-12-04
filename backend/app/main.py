import asyncio
import time
from contextlib import asynccontextmanager
from sqlalchemy import text

import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.cors import CORSMiddleware as StarletteCORSMiddleware
from app.routes import auth, room, music
from app.socket.events import sio
from app.store import ROOMS
from app.core.config import CORS_ORIGINS
from app.database.connection import async_session
from alembic import command
from alembic.config import Config as AlembicConfig


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Run database migrations on startup
    alembic_cfg = AlembicConfig("alembic.ini")
    command.upgrade(alembic_cfg, "head")

    async def cleanup_loop():
        while True:
            now = time.time()
            for code in list(ROOMS.keys()):
                if now - ROOMS[code]["last_accessed"] > 300:
                    del ROOMS[code]
            await asyncio.sleep(60)

    task = asyncio.create_task(cleanup_loop())
    yield
    task.cancel()


# FastAPI app for REST routes
fastapi_app = FastAPI(lifespan=lifespan)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

fastapi_app.include_router(auth.router, prefix="/auth")
fastapi_app.include_router(room.router, prefix="/rooms")
fastapi_app.include_router(music.router, prefix="/music")


@fastapi_app.get("/health")
async def health_check():
    """Health check endpoint for Render and load balancers."""
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "degraded", "database": "disconnected", "error": str(e)}


# Socket.IO ASGI app wraps the FastAPI app
socket_app = socketio.ASGIApp(sio, fastapi_app)

# Add CORS at the ASGI level to ensure all responses (including errors) have CORS headers
app = StarletteCORSMiddleware(
    socket_app,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
