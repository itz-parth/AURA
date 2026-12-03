from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select

from app.core.deps import set_refresh_cookie
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
)
from app.database.connection import async_session
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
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
