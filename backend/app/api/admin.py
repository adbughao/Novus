import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User

router = APIRouter(prefix="/admin", tags=["admin"])


class BotStatusOut(BaseModel):
    user_id: uuid.UUID
    paused: bool


@router.post("/bots/{bot_id}/pause", response_model=BotStatusOut)
async def pause_bot(
    bot_id: uuid.UUID,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> BotStatusOut:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    res = await db.execute(
        text("UPDATE bots SET paused = true WHERE user_id = :bot_id RETURNING user_id, paused"),
        {"bot_id": bot_id},
    )
    row = res.mappings().one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Bot not found")
    await db.execute(
        text(
            "INSERT INTO audit_log (actor_id, action, target) VALUES (:actor, 'bot_pause', :target)"
        ),
        {"actor": user.id, "target": str(bot_id)},
    )
    await db.commit()
    return BotStatusOut(**row)


@router.post("/bots/{bot_id}/resume", response_model=BotStatusOut)
async def resume_bot(
    bot_id: uuid.UUID,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> BotStatusOut:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    res = await db.execute(
        text("UPDATE bots SET paused = false WHERE user_id = :bot_id RETURNING user_id, paused"),
        {"bot_id": bot_id},
    )
    row = res.mappings().one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Bot not found")
    await db.execute(
        text(
            "INSERT INTO audit_log (actor_id, action, target) VALUES (:actor, 'bot_resume', :target)"
        ),
        {"actor": user.id, "target": str(bot_id)},
    )
    await db.commit()
    return BotStatusOut(**row)
