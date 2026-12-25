"""Institution-scoped administration for campus repository records."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User

router = APIRouter(prefix="/institutions", tags=["institutions"])


class AccessIn(BaseModel):
    access_level: str = Field(pattern="^(public|campus_only|restricted)$")


class AdminIn(BaseModel):
    username: str
    enabled: bool


@router.get("")
async def list_institutions(user: User = Depends(current_user),
                            db: AsyncSession = Depends(get_db)) -> list[dict]:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Platform admin required")
    rows = await db.execute(text("SELECT id, name, email_domain FROM institutions ORDER BY name"))
    return [dict(row) for row in rows.mappings()]


@router.post("/{iid}/admins")
async def assign_admin(iid: int, body: AdminIn, user: User = Depends(current_user),
                       db: AsyncSession = Depends(get_db)) -> dict:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Platform admin required")
    role = "institution_admin" if body.enabled else "student"
    target = await db.scalar(text("""
        UPDATE users SET role = :role WHERE username = :name AND institution_id = :iid
          AND email_verified AND deleted_at IS NULL AND NOT is_bot
          AND role IN ('student', 'institution_admin') RETURNING id
    """), {"role": role, "name": body.username, "iid": iid})
    if not target:
        raise HTTPException(status_code=404, detail="Verified institution member not found")
    await db.execute(text("""
        INSERT INTO audit_log (actor_id, action, target) VALUES (:uid, 'institution_role', :target)
    """), {"uid": user.id, "target": str(target)})
    await db.commit()
    return {"ok": True}


def institution_scope(user: User) -> int:
    if user.role != "institution_admin" or not user.email_verified or user.institution_id is None:
        raise HTTPException(status_code=403, detail="Institution admin required")
    return user.institution_id


@router.get("/me")
async def dashboard(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> dict:
    iid = institution_scope(user)
    institution = (await db.execute(text("SELECT id, name, email_domain FROM institutions WHERE id = :id"),
                                    {"id": iid})).mappings().one()
    members = await db.scalar(text("SELECT count(*) FROM users WHERE institution_id = :id AND deleted_at IS NULL"),
                              {"id": iid})
    papers = (await db.execute(text("""
        SELECT id, title, access_level FROM papers WHERE origin = 'campus' AND institution_id = :id
        ORDER BY id DESC LIMIT 200
    """), {"id": iid})).mappings().all()
    return {"institution": dict(institution), "members": members, "papers": [dict(p) for p in papers]}


@router.patch("/me/papers/{paper_id}")
async def set_access(paper_id: int, body: AccessIn, user: User = Depends(current_user),
                     db: AsyncSession = Depends(get_db)) -> dict:
    iid = institution_scope(user)
    found = await db.scalar(text("""
        UPDATE papers SET access_level = :access WHERE id = :pid AND institution_id = :iid
          AND origin = 'campus' RETURNING id
    """), {"access": body.access_level, "pid": paper_id, "iid": iid})
    if not found:
        raise HTTPException(status_code=404, detail="Paper not found")
    await db.execute(text("""
        INSERT INTO audit_log (actor_id, action, target) VALUES (:uid, 'paper_access', :target)
    """), {"uid": user.id, "target": str(paper_id)})
    await db.commit()
    return {"ok": True}
