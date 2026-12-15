from collections import defaultdict
import time

from app.core.config import COOKIE_SAMESITE, CORS_ORIGINS
from app.core.deps import clear_refresh_cookie, set_refresh_cookie
from app.core.security import (
    InvalidTokenError,
    TokenExpiredError,
    create_access_token,
    create_refresh_token,
    get_password_hash,
    revoke_refresh_token,
    rotate_refresh_token,
    validate_refresh_token,
    verify_password,
)
from app.database.connection import async_session
from app.models.user import User
from app.schemas.authSchema import (
    LoginRequest,
    LoginResponse,
    RefreshResponse,
    SignupRequest,
    SignupResponse,
)
from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

router = APIRouter()

_rate_limit_buckets: dict[tuple[str, str], list[float]] = defaultdict(list)


def _check_rate_limit(
    request: Request | None,
    bucket: str,
    max_requests: int = 20,
    window_seconds: int = 60,
) -> None:
    """Lightweight per-IP sliding-window rate limiter for auth endpoints."""
    if request is None:
        return
    now = time.monotonic()
    cutoff = now - window_seconds
    if len(_rate_limit_buckets) > 10000:
        _rate_limit_buckets.clear()
    client_ip = request.client.host if request.client else "unknown"
    key = (bucket, client_ip)
    timestamps = [ts for ts in _rate_limit_buckets[key] if ts > cutoff]
    if len(timestamps) >= max_requests:
        _rate_limit_buckets[key] = timestamps
        raise HTTPException(status_code=429, detail="Too many requests")
    timestamps.append(now)
    _rate_limit_buckets[key] = timestamps


@router.post("/register", response_model=SignupResponse)
async def register(req: SignupRequest, request: Request = None):
    _check_rate_limit(request, "register", max_requests=20, window_seconds=60)
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.username == req.username)
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Username already registered")
        result = await session.execute(select(User).where(User.email == req.email))
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Email already registered")
        user = User(
            username=req.username,
            email=req.email,
            hashed_password=get_password_hash(req.password),
        )
        session.add(user)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            raise HTTPException(
                status_code=400, detail="Username or email already registered"
            )
        await session.refresh(user)
        return SignupResponse(id=str(user.id), username=user.username, email=user.email)


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest, request: Request, response: Response):
    _check_rate_limit(request, "login", max_requests=20, window_seconds=60)
    async with async_session() as session:
        result = await session.execute(select(User).where(User.email == req.email))
        user = result.scalar_one_or_none()
        if not user or not verify_password(req.password, user.hashed_password):
            raise HTTPException(status_code=400, detail="Incorrect email or password")
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account is inactive")

        access_token = create_access_token(data={"sub": user.email})
        refresh_token = await create_refresh_token(
            session,
            user.id,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        set_refresh_cookie(response, refresh_token)

        return LoginResponse(
            access_token=access_token,
            id=str(user.id),
            username=user.username,
            email=user.email,
        )


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_token(request: Request, response: Response):
    _check_rate_limit(request, "refresh", max_requests=30, window_seconds=60)
    if COOKIE_SAMESITE == "none":
        origin = request.headers.get("origin")
        if not origin or origin.rstrip("/") not in CORS_ORIGINS:
            raise HTTPException(status_code=403, detail="Invalid origin")

    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Refresh token not found")

    async with async_session() as session:
        try:
            db_session = await validate_refresh_token(session, token, for_update=True)
        except (InvalidTokenError, TokenExpiredError):
            raise HTTPException(
                status_code=401, detail="Refresh token invalid or expired"
            )

        result = await session.execute(
            select(User).where(User.id == db_session.user_id)
        )
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="User not found or inactive")

        new_refresh = await rotate_refresh_token(
            session,
            db_session,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        set_refresh_cookie(response, new_refresh)
        new_access = create_access_token(data={"sub": user.email})
        return RefreshResponse(
            access_token=new_access,
            id=str(user.id),
            username=user.username,
            email=user.email,
        )


@router.post("/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if token:
        async with async_session() as session:
            await revoke_refresh_token(session, token)
    clear_refresh_cookie(response)
    return {"detail": "Logged out"}
