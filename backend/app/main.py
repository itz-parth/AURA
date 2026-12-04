import asyncio
import time
from contextlib import asynccontextmanager

import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.cors import CORSMiddleware as StarletteCORSMiddleware
from app.routes import auth, room, music
from app.socket.events import sio
from app.store import ROOMS
from app.core.config import CORS_ORIGINS


@asynccontextmanager
async def lifespan(app: FastAPI):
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
