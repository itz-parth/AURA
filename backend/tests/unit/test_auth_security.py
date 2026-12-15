from types import SimpleNamespace

import pytest
from fastapi import HTTPException, Response

from app.routes import auth as auth_routes
from app.routes.auth import _check_rate_limit, logout, refresh_token


def test_rate_limit_blocks_excess_requests():
    auth_routes._rate_limit_buckets.clear()
    req = SimpleNamespace(client=SimpleNamespace(host="10.0.0.99"))

    for _ in range(3):
        _check_rate_limit(req, "test-bucket", max_requests=3, window_seconds=60)

    with pytest.raises(HTTPException) as exc:
        _check_rate_limit(req, "test-bucket", max_requests=3, window_seconds=60)

    assert exc.value.status_code == 429
    auth_routes._rate_limit_buckets.clear()


@pytest.mark.asyncio
async def test_refresh_rejects_invalid_origin_when_samesite_none(monkeypatch):
    monkeypatch.setattr(auth_routes, "COOKIE_SAMESITE", "none")
    monkeypatch.setattr(auth_routes, "CORS_ORIGINS", ["https://aura-opal-pi.vercel.app"])
    auth_routes._rate_limit_buckets.clear()

    req = SimpleNamespace(
        client=SimpleNamespace(host="10.0.0.1"),
        headers={"origin": "https://evil.example.com"},
        cookies={"refresh_token": "tok"},
    )
    with pytest.raises(HTTPException) as exc:
        await refresh_token(request=req, response=Response())

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_logout_clears_refresh_cookie():
    req = SimpleNamespace(
        client=SimpleNamespace(host="10.0.0.1"),
        headers={},
        cookies={},
    )
    resp = Response()
    result = await logout(request=req, response=resp)

    assert result == {"detail": "Logged out"}
    assert "refresh_token=" in resp.headers.get("set-cookie", "")
