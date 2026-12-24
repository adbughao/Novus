from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User

router = APIRouter(prefix="/blocks", tags=["blocks"])


class BlockIn(BaseModel):
    username: str = Field(min_length=1, max_length=100)


async def blocked_pair(db: AsyncSession, first, second) -> bool:
    return bool(await db.scalar(text("""
        SELECT 1 FROM user_blocks WHERE
          (blocker_id = :a AND blocked_id = :b) OR
          (blocker_id = :b AND blocked_id = :a) LIMIT 1
    """), {"a": first, "b": second}))


@router.get("")
async def list_blocks(user: User = Depends(current_user),
                      db: AsyncSession = Depends(get_db)) -> list[str]:
    return list((await db.scalars(text("""
        SELECT u.username FROM user_blocks b JOIN users u ON u.id = b.blocked_id
        WHERE b.blocker_id = :uid ORDER BY u.username
    """), {"uid": user.id})).all())


@router.post("")
async def block(body: BlockIn, user: User = Depends(current_user),
                db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    target = await db.scalar(text("""
        SELECT id FROM users WHERE username = :name AND deleted_at IS NULL
    """), {"name": body.username.strip()})
    if not target or target == user.id:
        raise HTTPException(status_code=400, detail="Invalid student")
    await db.execute(text("""
        INSERT INTO user_blocks (blocker_id, blocked_id) VALUES (:uid, :target)
        ON CONFLICT DO NOTHING
    """), {"uid": user.id, "target": target})
    await db.commit()
    return {"ok": True}


@router.delete("/{username}")
async def unblock(username: str, user: User = Depends(current_user),
                  db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    await db.execute(text("""
        DELETE FROM user_blocks WHERE blocker_id = :uid AND blocked_id IN
          (SELECT id FROM users WHERE username = :name)
    """), {"uid": user.id, "name": username})
    await db.commit()
    return {"ok": True}
