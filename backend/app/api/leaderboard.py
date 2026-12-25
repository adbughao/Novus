from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


class Visibility(BaseModel):
    visible: bool


@router.get("")
async def rankings(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> dict:
    enabled = await db.scalar(text("SELECT value FROM feed_settings WHERE key='leaderboard_enabled'"))
    if not enabled:
        return {"visible": False, "rankings": [], "enabled": False}
    rows = await db.execute(text("""
        SELECT u.username, u.rank_points FROM users u JOIN user_settings s ON s.user_id = u.id
        WHERE s.leaderboard_visible AND NOT u.is_bot AND u.role = 'student' AND u.deleted_at IS NULL
        ORDER BY u.rank_points DESC, u.username LIMIT 50
    """))
    visible = await db.scalar(text("SELECT leaderboard_visible FROM user_settings WHERE user_id = :uid"),
                              {"uid": user.id})
    return {"visible": bool(visible), "rankings": [dict(row) for row in rows.mappings()], "enabled": True}


@router.patch("")
async def set_visibility(body: Visibility, user: User = Depends(current_user),
                         db: AsyncSession = Depends(get_db)) -> dict:
    await db.execute(text("""
        INSERT INTO user_settings (user_id, leaderboard_visible) VALUES (:uid, :visible)
        ON CONFLICT (user_id) DO UPDATE SET leaderboard_visible = EXCLUDED.leaderboard_visible
    """), {"uid": user.id, "visible": body.visible})
    await db.commit()
    return {"visible": body.visible}
