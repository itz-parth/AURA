from types import SimpleNamespace


class FakeRequest:
    def __init__(
        self,
        host: str = "127.0.0.1",
        user_agent: str = "test-agent",
        cookies: dict | None = None,
    ):
        self.client = SimpleNamespace(host=host)
        self.headers = {"user-agent": user_agent}
        self.cookies = cookies or {}
