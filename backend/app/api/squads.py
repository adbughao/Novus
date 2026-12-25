from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/squads", tags=["squads"])


class SquadIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    proposal_id: int | None = None


class InviteIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)


class Decision(BaseModel):
    accept: bool


@router.post("", status_code=201)
async def create_squad(body: SquadIn, user: User = Depends(current_user),
                       db: AsyncSession = Depends(get_db)) -> dict:
    await enforce_limit("squad_create", str(user.id), 10, 3600)
    if body.proposal_id is not None and not await db.scalar(text("""
        SELECT 1 FROM proposals WHERE id = :id AND user_id = :uid
    """), {"id": body.proposal_id, "uid": user.id}):
        raise HTTPException(status_code=404, detail="Proposal not found")
    sid = await db.scalar(text("""
        INSERT INTO squads (name, owner_id, proposal_id) VALUES (:name, :uid, :pid) RETURNING id
    """), {"name": body.name.strip(), "uid": user.id, "pid": body.proposal_id})
    await db.execute(text("INSERT INTO squad_members (squad_id, user_id) VALUES (:sid, :uid)"),
                     {"sid": sid, "uid": user.id})
    await db.commit()
    return {"id": sid}


@router.get("")
async def list_squads(user: User = Depends(current_user),
                      db: AsyncSession = Depends(get_db)) -> dict:
    squads = (await db.execute(text("""
        SELECT s.id, s.name, s.owner_id FROM squads s JOIN squad_members m ON m.squad_id = s.id
        WHERE m.user_id = :uid ORDER BY s.id DESC
    """), {"uid": user.id})).mappings().all()
    invites = (await db.execute(text("""
        SELECT i.id, s.name FROM squad_invites i JOIN squads s ON s.id = i.squad_id
        WHERE i.to_user = :uid AND i.status = 'pending' ORDER BY i.id DESC
    """), {"uid": user.id})).mappings().all()
    return {"squads": [dict(r) for r in squads], "invites": [dict(r) for r in invites]}


@router.post("/{sid}/invites", status_code=201)
async def invite(sid: int, body: InviteIn, user: User = Depends(current_user),
                 db: AsyncSession = Depends(get_db)) -> dict:
    await enforce_limit("squad_invite", str(user.id), 20, 3600)
    if not await db.scalar(text("SELECT 1 FROM squads WHERE id = :sid AND owner_id = :uid"),
                           {"sid": sid, "uid": user.id}):
        raise HTTPException(status_code=403, detail="Squad owner required")
    target = await db.scalar(text("SELECT id FROM users WHERE username = :name AND role = 'student' AND deleted_at IS NULL"),
                             {"name": body.username.strip()})
    if not target or target == user.id or await db.scalar(text("""
        SELECT 1 FROM squad_members WHERE squad_id = :sid AND user_id = :uid
    """), {"sid": sid, "uid": target}):
        raise HTTPException(status_code=400, detail="Invalid invitee")
    await db.execute(text("""
        INSERT INTO squad_invites (squad_id, to_user) VALUES (:sid, :uid)
        ON CONFLICT (squad_id, to_user) DO UPDATE SET status = 'pending'
    """), {"sid": sid, "uid": target})
    await db.execute(text("""
        INSERT INTO push_outbox (user_id, title, body, path)
        SELECT :uid, 'Novus', 'You have a squad invitation.', '/?tab=squads'
        WHERE EXISTS (SELECT 1 FROM push_subscriptions WHERE user_id = :uid)
    """), {"uid": target})
    await db.commit()
    return {"ok": True}


@router.post("/invites/{invite_id}/respond")
async def respond(invite_id: int, body: Decision, user: User = Depends(current_user),
                  db: AsyncSession = Depends(get_db)) -> dict:
    sid = await db.scalar(text("""
        UPDATE squad_invites SET status = :status WHERE id = :id AND to_user = :uid
        AND status = 'pending' RETURNING squad_id
    """), {"status": "accepted" if body.accept else "declined", "id": invite_id, "uid": user.id})
    if sid is None:
        raise HTTPException(status_code=404, detail="Pending invite not found")
    if body.accept:
        await db.execute(text("""
            INSERT INTO squad_members (squad_id, user_id) VALUES (:sid, :uid) ON CONFLICT DO NOTHING
        """), {"sid": sid, "uid": user.id})
    await db.commit()
    return {"ok": True}
