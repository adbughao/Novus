import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel
import redis.asyncio as aioredis

from app.api.auth import current_user
from app.config import settings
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
) -> dict[str, bool]:
    r = await get_valkey()
    try:
        if body.invisible:
            # Invisible users never write to the public presence set.
            await r.setex(f"hidden:{cid}:{user.id}", 30, "1")
            await r.delete(f"presence:{cid}:{user.id}")
        else:
            payload = json.dumps({"user_id": str(user.id), "username": user.username, "seat": body.seat})
            await r.setex(f"presence:{cid}:{user.id}", 30, payload)
            await r.delete(f"hidden:{cid}:{user.id}")
    finally:
        await r.aclose()
    return {"ok": True}


@router.get("/{cid}/presence")
async def list_presence(cid: int) -> list[dict]:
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
