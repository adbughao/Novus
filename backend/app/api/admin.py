import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User

router = APIRouter(prefix="/admin", tags=["admin"])


class BotStatusOut(BaseModel):
    user_id: uuid.UUID
    paused: bool


class SourceUpdate(BaseModel):
    enabled: bool


class InstitutionIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email_domain: str = Field(pattern=r"^[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", max_length=253)


@router.get("/presence-log")
async def presence_log(user: User = Depends(current_user),
                       db: AsyncSession = Depends(get_db)) -> list[dict]:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    rows = await db.execute(text("""
        SELECT user_id, place_type, place_id, was_invisible, entered_at
        FROM presence_log ORDER BY entered_at DESC LIMIT 100
    """))
    await db.execute(text("""
        INSERT INTO audit_log (actor_id, action, target) VALUES (:uid, 'presence_log_view', 'recent')
    """), {"uid": user.id})
    await db.commit()
    return [dict(row) for row in rows.mappings()]


@router.post("/institutions", status_code=201)
async def create_institution(body: InstitutionIn, user: User = Depends(current_user),
                             db: AsyncSession = Depends(get_db)) -> dict:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    domain = body.email_domain.lower()
    existing = await db.scalar(text("SELECT id FROM institutions WHERE lower(email_domain) = :domain"),
                               {"domain": domain})
    if existing:
        raise HTTPException(status_code=409, detail="Institution domain already exists")
    iid = await db.scalar(text("""
        INSERT INTO institutions (name, email_domain) VALUES (:name, :domain) RETURNING id
    """), {"name": body.name.strip(), "domain": domain})
    await db.commit()
    return {"id": iid, "name": body.name.strip(), "email_domain": domain}


@router.get("/sources")
async def list_sources(user: User = Depends(current_user),
                       db: AsyncSession = Depends(get_db)) -> list[dict]:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    rows = await db.execute(text("""
        SELECT id, name, adapter, kind, enabled, last_sync_at, last_status FROM sources ORDER BY name
    """))
    return [dict(row) for row in rows.mappings()]


@router.patch("/sources/{source_id}")
async def update_source(source_id: int, body: SourceUpdate, user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    found = await db.scalar(text("""
        UPDATE sources SET enabled = :enabled,
          config = COALESCE(config, '{}'::jsonb) - 'health'
        WHERE id = :id RETURNING id
    """), {"enabled": body.enabled, "id": source_id})
    if found is None:
        raise HTTPException(status_code=404, detail="Source not found")
    await db.execute(text("""
        INSERT INTO audit_log (actor_id, action, target) VALUES (:uid, 'source_update', :target)
    """), {"uid": user.id, "target": str(source_id)})
    await db.commit()
    return {"ok": True}


@router.get("/bots")
async def list_bots(user: User = Depends(current_user),
                    db: AsyncSession = Depends(get_db)) -> list[dict]:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    result = await db.execute(text("""
        SELECT b.user_id, u.username, b.paused, b.daily_cap
        FROM bots b JOIN users u ON u.id = b.user_id ORDER BY u.username
    """))
    return [dict(row) for row in result.mappings()]


@router.delete("/bots/{bot_id}/posts")
async def delete_bot_posts(bot_id: uuid.UUID, user: User = Depends(current_user),
                           db: AsyncSession = Depends(get_db)) -> dict[str, int]:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    exists = await db.scalar(text("SELECT 1 FROM bots WHERE user_id = :uid"), {"uid": bot_id})
    if not exists:
        raise HTTPException(status_code=404, detail="Bot not found")
    result = await db.execute(text("DELETE FROM posts WHERE author_id = :uid"), {"uid": bot_id})
    await db.execute(text("""
        INSERT INTO audit_log (actor_id, action, target) VALUES (:uid, 'bot_posts_delete', :target)
    """), {"uid": user.id, "target": str(bot_id)})
    await db.commit()
    return {"deleted": result.rowcount}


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
