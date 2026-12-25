from datetime import UTC, datetime, timedelta
import uuid

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
import jwt
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models.core import User, UserSettings
from app.moderation.rate_limit import enforce_limit
from app.notifications.email import mail_configured, send_verification

router = APIRouter(prefix="/auth", tags=["auth"])
ph = PasswordHasher()
COOKIE_NAME = "novus_token"


class RegisterIn(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    username: str
    role: str
    rank_points: int
    verification_required: bool = False
    avatar: dict = Field(default_factory=dict)


class EmailIn(BaseModel):
    email: EmailStr


class VerifyIn(BaseModel):
    token: str


def verification_token(user_id: uuid.UUID) -> str:
    return jwt.encode({
        "sub": str(user_id), "type": "email_verify",
        "exp": datetime.now(UTC) + timedelta(hours=24),
    }, settings.jwt_secret, algorithm="HS256")


async def send_account_verification(user: User) -> None:
    try:
        await send_verification(user.email, verification_token(user.id))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Verification email could not be sent") from exc




def create_token(user_id: uuid.UUID, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "exp": datetime.now(UTC) + timedelta(days=7),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


async def current_user(request: Request, db: AsyncSession = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        if payload.get("type", "access") != "access":
            raise ValueError("Invalid token type")
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc

    result = await db.execute(select(User).where(User.id == user_id, User.deleted_at.is_(None)))
    user = result.scalar_one_or_none()
    if not user or user.banned:
        raise HTTPException(status_code=401, detail="User not found")
    return user


async def optional_user(request: Request, db: AsyncSession = Depends(get_db)) -> User | None:
    if not request.cookies.get(COOKIE_NAME):
        return None
    try:
        return await current_user(request, db)
    except HTTPException as exc:
        if exc.status_code != 401:
            raise
        return None


@router.post("/register", response_model=UserOut)
async def register(body: RegisterIn, response: Response, db: AsyncSession = Depends(get_db)):
    await enforce_limit("register", str(body.email), 5, 300)
    if settings.require_school_email and not body.email.endswith(".edu.ph"):
        raise HTTPException(status_code=400, detail="School email required")
    if settings.require_school_email and not mail_configured():
        raise HTTPException(status_code=503, detail="Email verification is not configured")

    existing = await db.execute(
        select(User).where((User.email == body.email) | (User.username == body.username))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email or username already registered")

    user = User(
        email=body.email,
        username=body.username,
        password_hash=ph.hash(body.password),
        role="student",
    )
    db.add(user)
    await db.flush()
    db.add(UserSettings(user_id=user.id))
    await db.commit()
    await db.refresh(user)

    if settings.require_school_email:
        await send_account_verification(user)
        return UserOut(id=user.id, email=user.email, username=user.username, role=user.role,
                       rank_points=user.rank_points, verification_required=True)

    token = create_token(user.id, user.role)
    response.set_cookie(COOKIE_NAME, token, httponly=True, samesite="lax", secure=settings.secure_cookies)
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role,
        rank_points=user.rank_points,
        avatar=user.avatar or {},
    )


@router.post("/login", response_model=UserOut)
async def login(body: LoginIn, response: Response, db: AsyncSession = Depends(get_db)):
    await enforce_limit("login", str(body.email), 10, 300)
    result = await db.execute(select(User).where(User.email == body.email, User.deleted_at.is_(None)))
    user = result.scalar_one_or_none()
    if not user or user.banned:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if user.is_bot or (settings.require_school_email and not user.email_verified):
        raise HTTPException(status_code=403, detail="Email verification required")
    try:
        ph.verify(user.password_hash, body.password)
    except VerifyMismatchError as exc:
        raise HTTPException(status_code=401, detail="Invalid credentials") from exc

    token = create_token(user.id, user.role)
    response.set_cookie(COOKIE_NAME, token, httponly=True, samesite="lax", secure=settings.secure_cookies)
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role,
        rank_points=user.rank_points,
        avatar=user.avatar or {},
    )


@router.post("/logout")
async def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(COOKIE_NAME, secure=settings.secure_cookies, httponly=True, samesite="lax")
    return {"ok": True}


@router.post("/verify")
async def verify_email(body: VerifyIn, db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    try:
        payload = jwt.decode(body.token, settings.jwt_secret, algorithms=["HS256"])
        if payload.get("type") != "email_verify":
            raise ValueError("Invalid token type")
        uid = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=400, detail="Invalid or expired verification link") from exc
    user = await db.scalar(select(User).where(User.id == uid, User.deleted_at.is_(None)))
    if not user or user.is_bot:
        raise HTTPException(status_code=400, detail="Invalid verification link")
    user.email_verified = True
    domain = user.email.rsplit("@", 1)[-1].lower()
    institution_ids = (await db.scalars(text("""
        SELECT id FROM institutions WHERE lower(email_domain) = :domain
    """), {"domain": domain})).all()
    user.institution_id = institution_ids[0] if len(institution_ids) == 1 else None
    await db.commit()
    return {"ok": True}


@router.post("/resend-verification")
async def resend_verification(body: EmailIn, db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    await enforce_limit("verify_resend", str(body.email), 3, 3600)
    if not settings.require_school_email or not mail_configured():
        raise HTTPException(status_code=503, detail="Email verification is unavailable")
    user = await db.scalar(select(User).where(
        User.email == body.email, User.deleted_at.is_(None), User.is_bot.is_(False)
    ))
    if user and not user.email_verified:
        await send_account_verification(user)
    return {"ok": True}


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(current_user)) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role,
        rank_points=user.rank_points,
        avatar=user.avatar or {},
    )


@router.get("/badges")
async def my_badges(user: User = Depends(current_user),
                    db: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await db.execute(text("""
        SELECT b.code, b.name, ub.earned_at FROM user_badges ub
        JOIN badges b ON b.id = ub.badge_id WHERE ub.user_id = :uid ORDER BY ub.earned_at
    """), {"uid": user.id})
    return [dict(row) for row in rows.mappings()]
