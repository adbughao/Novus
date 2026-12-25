import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel
import redis.asyncio as aioredis

from app.api.auth import current_user
from app.api.channels import require_channel_access
from app.config import settings
from app.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.models.core import User

router = APIRouter(prefix="/channels", tags=["presence"])


class PresenceIn(BaseModel):
    invisible: bool = False
    seat: int | None = None


async def get_valkey() -> aioredis.Redis:
    return aioredis.from_url(settings.valkey_url, decode_responses=True)


@router.post("/{cid}/presence")
async def heartbeat(
    cid: int,
    body: PresenceIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    await require_channel_access(db, cid, user)
    await db.execute(text("""
        INSERT INTO presence_log (user_id, place_type, place_id, was_invisible)
        SELECT :uid, 'channel', :cid, :hidden WHERE NOT EXISTS (
          SELECT 1 FROM presence_log WHERE user_id = :uid AND place_type = 'channel'
            AND place_id = :cid AND was_invisible = :hidden AND entered_at > now() - interval '15 minutes'
        )
    """), {"uid": user.id, "cid": cid, "hidden": body.invisible})
    await db.commit()
    r = await get_valkey()
    try:
        seat_script = """
            local selected = 0
            for i = 1, 20 do
                local key = 'seat:' .. ARGV[1] .. ':' .. i
                local owner = redis.call('GET', key)
                if owner == ARGV[2] then
                    if ARGV[3] == 'hidden' then redis.call('DEL', key)
                    else redis.call('EXPIRE', key, 30); selected = i end
                end
            end
            if selected == 0 and ARGV[3] ~= 'hidden' then
                for i = 1, 20 do
                    local key = 'seat:' .. ARGV[1] .. ':' .. i
                    if redis.call('SET', key, ARGV[2], 'NX', 'EX', 30) then
                        selected = i; break
                    end
                end
            end
            return selected
        """
        seat = await r.eval(seat_script, 0, str(cid), str(user.id),
                            "hidden" if body.invisible else "visible")
        if body.invisible:
            # Invisible users never write to the public presence set.
            await r.setex(f"hidden:{cid}:{user.id}", 30, "1")
            await r.delete(f"presence:{cid}:{user.id}")
        else:
            skin = await db.scalar(text("SELECT skin_id FROM labs WHERE user_id = :uid"), {"uid": user.id})
            payload = json.dumps({"user_id": str(user.id), "username": user.username,
                                  "seat": seat or None, "skin_id": skin, "avatar": user.avatar or {}})
            await r.setex(f"presence:{cid}:{user.id}", 30, payload)
            await r.delete(f"hidden:{cid}:{user.id}")
    finally:
        await r.aclose()
    return {"ok": True}


@router.get("/{cid}/presence")
async def list_presence(cid: int, user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)) -> list[dict]:
    await require_channel_access(db, cid, user)
    r = await get_valkey()
    people: list[dict] = []
    try:
        async for key in r.scan_iter(match=f"presence:{cid}:*"):
            raw = await r.get(key)
            if raw:
                people.append(json.loads(raw))
    finally:
        await r.aclose()
    return people
