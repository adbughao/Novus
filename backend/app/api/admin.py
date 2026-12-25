import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from urllib.parse import urlsplit
import ipaddress
import socket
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


class NewSource(BaseModel):
    name: str = Field(min_length=3, max_length=80, pattern=r"^[a-z0-9_]+$")
    url: str = Field(max_length=500)
    kind: str = Field(pattern="^(issue|release|paper)$")


def public_https_url(url: str) -> bool:
    try:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.port not in (None, 443):
            return False
        addresses = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
        return bool(addresses) and all(ipaddress.ip_address(a[4][0]).is_global for a in addresses)
    except (ValueError, OSError):
        return False


@router.get("/users")
async def users(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    rows = await db.execute(text("""SELECT id,username,role,banned FROM users
      WHERE deleted_at IS NULL AND NOT is_bot ORDER BY created_at DESC LIMIT 200"""))
    return [dict(r) for r in rows.mappings()]


@router.patch("/users/{uid}")
async def ban_user(uid: uuid.UUID, body: SourceUpdate, user: User = Depends(current_user),
                   db: AsyncSession = Depends(get_db)):
    if user.role != "admin" or uid == user.id:
        raise HTTPException(403, "Admin required")
    found = await db.scalar(text("""UPDATE users SET banned=:banned WHERE id=:id AND role='student'
      AND NOT is_bot RETURNING id"""), {"banned": not body.enabled, "id": uid})
    if not found:
        raise HTTPException(404, "Student not found")
    await db.execute(text("INSERT INTO audit_log(actor_id,action,target) VALUES (:uid,'account_ban',:target)"),
                     {"uid": user.id, "target": str(uid) + (":unban" if body.enabled else ":ban")})
    await db.commit()
    return {"ok": True}


@router.delete("/users/{uid}")
async def remove_user(uid: uuid.UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if user.role != "admin" or uid == user.id:
        raise HTTPException(403, "Admin required")
    found = await db.scalar(text("""UPDATE users SET banned=true, deleted_at=now(),
      email=:email, username=:name, password_hash='disabled', email_verified=false, institution_id=NULL, avatar='{}'::jsonb
      WHERE id=:id AND role='student' AND NOT is_bot AND deleted_at IS NULL RETURNING id"""),
      {"id": uid, "email": f"deleted-{uid}@invalid.local", "name": f"deleted-{uid.hex}"})
    if not found:
        raise HTTPException(404, "Student not found")
    for table in ("social_profiles", "saved_items", "social_posts", "social_likes", "engagement_events",
                  "user_settings", "push_subscriptions", "push_outbox"):
        await db.execute(text(f"DELETE FROM {table} WHERE user_id=:id" if table != "social_posts"
                              else "DELETE FROM social_posts WHERE author_id=:id"), {"id": uid})
    await db.execute(text("DELETE FROM connections WHERE requester=:id OR recipient=:id"), {"id": uid})
    await db.execute(text("INSERT INTO audit_log(actor_id,action,target) VALUES (:uid,'account_remove',:target)"),
                     {"uid": user.id, "target": str(uid)})
    await db.commit()
    return {"ok": True}


@router.post("/sources", status_code=201)
async def add_source(body: NewSource, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    import json
    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    if not public_https_url(body.url):
        raise HTTPException(400, "Public HTTPS feed required")
    found = await db.scalar(text("SELECT id FROM sources WHERE name=:name"), {"name": body.name})
    if found:
        raise HTTPException(409, "Source name exists")
    sid = await db.scalar(text("""INSERT INTO sources(kind,adapter,name,enabled,config)
      VALUES (:kind,'managed_rss',:name,true,CAST(:config AS jsonb)) RETURNING id"""),
      {"kind": body.kind, "name": body.name, "config": json.dumps({"url": body.url})})
    await db.execute(text("INSERT INTO audit_log(actor_id,action,target) VALUES (:uid,'source_add',:target)"),
                     {"uid": user.id, "target": str(sid)})
    await db.commit()
    return {"id": sid}


@router.get("/feedback")
async def feedback_queue(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    rows = await db.execute(text("""SELECT id,category,body,status,created_at,testimonial_consent,
      testimonial_approved FROM feedback ORDER BY id DESC LIMIT 100"""))
    return [dict(r) for r in rows.mappings()]


@router.patch("/feedback/{fid}/testimonial")
async def approve_testimonial(fid: int, body: SourceUpdate, user: User = Depends(current_user),
                              db: AsyncSession = Depends(get_db)):
    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    found = await db.scalar(text("""UPDATE feedback SET testimonial_approved=:v
      WHERE id=:id AND testimonial_consent AND category='feedback' RETURNING id"""),
      {"v": body.enabled, "id": fid})
    if not found:
        raise HTTPException(404, "Consenting feedback not found")
    await db.execute(text("INSERT INTO audit_log(actor_id,action,target) VALUES (:uid,'testimonial_review',:target)"),
                     {"uid": user.id, "target": str(fid)})
    await db.commit()
    return {"ok": True}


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


@router.get("/overview")
async def overview(user: User = Depends(current_user),
                   db: AsyncSession = Depends(get_db)) -> dict:
    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    row = (await db.execute(text("""
      SELECT
        (SELECT count(*) FROM issues WHERE visibility='public') AS issues,
        (SELECT count(*) FROM releases) AS releases,
        (SELECT count(*) FROM papers WHERE access_level='public') AS papers,
        (SELECT count(*) FROM proposals) AS proposals,
        (SELECT count(*) FROM users WHERE role='student' AND NOT is_bot AND deleted_at IS NULL) AS students,
        (SELECT count(*) FROM users WHERE banned AND deleted_at IS NULL) AS banned,
        (SELECT count(*) FROM reports WHERE status='open') AS open_reports,
        (SELECT count(*) FROM sources WHERE enabled) AS enabled_sources
    """))).mappings().one()
    return dict(row)


@router.delete("/sources/{source_id}")
async def delete_source(source_id: int, user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    found = await db.scalar(text("""
      DELETE FROM sources WHERE id = :id AND adapter = 'managed_rss' RETURNING id
    """), {"id": source_id})
    if found is None:
        raise HTTPException(404, "Managed source not found (built-in sources can be disabled)")
    await db.execute(text("""
      INSERT INTO audit_log(actor_id, action, target) VALUES (:uid, 'source_delete', :target)
    """), {"uid": user.id, "target": str(source_id)})
    await db.commit()
    return {"ok": True}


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
