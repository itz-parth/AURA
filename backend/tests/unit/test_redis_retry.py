import pytest
from redis.exceptions import RedisError

from app.database.redis import redis_retry


class _FakeRedis:

    def __init__(self, fail_times: int = 0):
        self.fail_times = fail_times
        self.calls = 0

    async def get(self, key):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RedisError("connection lost")
        return "value"


@pytest.mark.asyncio
async def test_redis_retry_succeeds_on_first_try():
    r = _FakeRedis(fail_times=0)
    result = await redis_retry(r.get, "key")
    assert result == "value"
    assert r.calls == 1


@pytest.mark.asyncio
async def test_redis_retry_recovers_after_failures():
    r = _FakeRedis(fail_times=2)
    result = await redis_retry(r.get, "key")
    assert result == "value"
    assert r.calls == 3


@pytest.mark.asyncio
async def test_redis_retry_raises_after_max_attempts():
    r = _FakeRedis(fail_times=5)
    with pytest.raises(RedisError):
        await redis_retry(r.get, "key")
    assert r.calls == 3