from datetime import datetime, timedelta, timezone

from app.models.session import Session


class ScalarResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value


class FakeDb:
    def __init__(self, found=None):
        self.found = found
        self.added = []
        self.commits = 0

    def add(self, obj):
        self.added.append(obj)

    async def commit(self):
        self.commits += 1

    async def execute(self, statement):
        return ScalarResult(self.found)


def make_session(**overrides):
    values = {
        "user_id": "user-1",
        "hashed_token": "hashed",
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    values.update(overrides)
    return Session(**values)
