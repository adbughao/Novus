"""Self-service account data controls."""
import uuid

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import COOKIE_NAME, current_user
from app.config import settings
from app.db import get_db
from app.models.core import User
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/privacy", tags=["privacy"])
passwords = PasswordHasher()


class ProfileIn(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")


class DeleteIn(BaseModel):
    password: str = Field(min_length=1, max_length=128)


@router.get("/export")
async def export_data(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> dict:
    data = {"account": {"username": user.username, "email": user.email,
                        "email_verified": user.email_verified, "avatar": user.avatar or {}}}
    queries = {
        "settings": "SELECT invisible_default, hall_enabled, reduce_motion, ai_provider, ai_model FROM user_settings WHERE user_id = :uid",
        "issues": "SELECT id, title, body, is_anonymous FROM issues WHERE author_id = :uid",
        "posts": "SELECT id, channel_id, body, created_at FROM posts WHERE author_id = :uid",
        "messages": "SELECT id, channel_id, body, created_at FROM chat_messages WHERE author_id = :uid",
        "annotations": "SELECT id, hotspot, body, created_at FROM annotations WHERE author_id = :uid",
        "lab": "SELECT access, show_visitor_avatars, annotations_from, skin_id, layout FROM labs WHERE user_id = :uid",
        "presence_log": "SELECT place_type, place_id, was_invisible, entered_at FROM presence_log WHERE user_id = :uid",
        "reports": "SELECT target_type, target_id, reason, status, created_at FROM reports WHERE reporter_id = :uid",
        "proposals": "SELECT id, title, summary FROM proposals WHERE user_id = :uid",
        "social_profile": "SELECT bio,show_saved FROM social_profiles WHERE user_id=:uid",
        "social_posts": "SELECT id,body,audience,created_at FROM social_posts WHERE author_id=:uid",
        "saved_items": "SELECT kind,item_id,created_at FROM saved_items WHERE user_id=:uid",
        "connections": "SELECT requester,recipient,status FROM connections WHERE requester=:uid OR recipient=:uid",
        "feedback": "SELECT category,body,testimonial_consent FROM feedback WHERE user_id=:uid",
    }
    for key, query in queries.items():
        data[key] = [dict(row) for row in (await db.execute(text(query), {"uid": user.id})).mappings()]
    return data


@router.patch("/profile")
async def correct_profile(body: ProfileIn, user: User = Depends(current_user),
                          db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    existing = await db.scalar(select(User.id).where(User.username == body.username, User.id != user.id))
    if existing:
        raise HTTPException(status_code=409, detail="Username already in use")
    user.username = body.username
    await db.commit()
    return {"ok": True}


@router.delete("/account")
async def delete_account(body: DeleteIn, response: Response, user: User = Depends(current_user),
                         db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    await enforce_limit("account_delete", str(user.id), 5, 3600)
    try:
        passwords.verify(user.password_hash, body.password)
    except VerifyMismatchError as exc:
        raise HTTPException(status_code=403, detail="Incorrect password") from exc
    if user.role == "admin" or user.is_bot:
        raise HTTPException(status_code=403, detail="Contact the platform administrator")
    from datetime import UTC, datetime
    user.deleted_at = datetime.now(UTC)
    user.email = f"deleted-{uuid.uuid4()}@invalid.local"
    user.username = f"deleted-{uuid.uuid4().hex}"
    user.password_hash = "disabled"
    user.email_verified = False
    user.institution_id = None
    user.avatar = {}
    await db.execute(text("DELETE FROM squads WHERE owner_id = :uid"), {"uid": user.id})
    await db.execute(text("DELETE FROM connections WHERE requester=:uid OR recipient=:uid"), {"uid": user.id})
    for table in ("social_profiles", "saved_items", "social_posts", "social_likes", "engagement_events",
                  "user_settings", "labs", "lab_invites", "user_blocks", "lab_blocks",
                  "channel_members", "squad_members", "squad_invites", "user_badges",
                  "push_subscriptions", "push_outbox", "lab_visit_daily"):
        conditions = {
            "social_posts": "author_id = :uid",
            "lab_invites": "owner_id = :uid OR visitor_id = :uid",
            "user_blocks": "blocker_id = :uid OR blocked_id = :uid",
            "lab_blocks": "lab_user_id = :uid OR blocked_user_id = :uid",
            "squad_invites": "to_user = :uid",
            "lab_visit_daily": "owner_id = :uid",
        }
        await db.execute(text(f"DELETE FROM {table} WHERE {conditions.get(table, 'user_id = :uid')}"),
                         {"uid": user.id})
    await db.commit()
    response.delete_cookie(COOKIE_NAME, secure=settings.secure_cookies, httponly=True, samesite="lax")
    return {"ok": True}
