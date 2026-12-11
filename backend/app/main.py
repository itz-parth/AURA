from contextlib import asynccontextmanager

import redis.asyncio as redis
import socketio
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from app.routes import auth, room, music
from app.socket.events import sio
from app.database.redis import close_redis, redis_client
from app.database.connection import close_db
from app.core.config import CORS_ORIGINS

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_redis()
    await close_db()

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


@fastapi_app.api_route("/health", methods=["GET", "HEAD"], include_in_schema=False)
async def health():
    try:
        await redis_client.ping()
    except redis.RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="redis unavailable",
        )
    return {"status": "ok", "service": "aura-backend"}


app = socketio.ASGIApp(sio, fastapi_app)
