from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select

from app.core.deps import set_refresh_cookie
from app.core.security import (
    InvalidTokenError,
    TokenExpiredError,
    create_access_token,
    create_refresh_token,
    get_password_hash,
    rotate_refresh_token,
    validate_refresh_token,
    verify_password,
)
from app.database.connection import async_session
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshResponse,
    SignupRequest,
    SignupResponse,
)

router = APIRouter()


@router.post("/register", response_model=SignupResponse)
async def register(req: SignupRequest):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.username == req.username))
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
        await session.commit()
        await session.refresh(user)
        return SignupResponse(id=str(user.id), username=user.username, email=user.email)


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest, request: Request, response: Response):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.email == req.email))
        user = result.scalar_one_or_none()
        if not user or not verify_password(req.password, user.hashed_password):
            raise HTTPException(
                status_code=400, detail="Incorrect email or password"
            )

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
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Refresh token not found")

    async with async_session() as session:
        try:
            db_session = await validate_refresh_token(session, token)
        except (InvalidTokenError, TokenExpiredError):
            raise HTTPException(
                status_code=401, detail="Refresh token invalid or expired"
            )

        result = await session.execute(
            select(User).where(User.id == db_session.user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        new_refresh = await rotate_refresh_token(
            session,
            db_session,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        set_refresh_cookie(response, new_refresh)
        new_access = create_access_token(data={"sub": user.email})
        return RefreshResponse(access_token=new_access)