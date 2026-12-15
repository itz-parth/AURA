import asyncio

import redis.asyncio as redis
from app.core.config import REDIS_URL


redis_client = redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_timeout=5.0,
    socket_connect_timeout=5.0,
)

RETRY_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 0.5


async def redis_retry(func, *args, **kwargs):
    last_error = None
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            return await func(*args, **kwargs)
        except redis.RedisError as exc:
            last_error = exc
            if attempt == RETRY_ATTEMPTS:
                break
            await asyncio.sleep(RETRY_DELAY_SECONDS * attempt)
    raise last_error


async def close_redis() -> None:
    await redis_client.aclose()
