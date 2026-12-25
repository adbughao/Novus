"""Opt-in Web Push subscriptions for squad invitations."""
import base64
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.config import settings
from app.db import get_db
from app.models.core import User
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/push", tags=["push"])


def valid_endpoint(endpoint: str) -> bool:
    try:
        url = urlsplit(endpoint)
        host = url.hostname or ""
        return (url.scheme == "https" and url.port in (None, 443) and not url.username
                and not url.password and not url.fragment and bool(url.path)
                and (host in {"fcm.googleapis.com", "updates.push.services.mozilla.com",
                              "web.push.apple.com"} or host.endswith(".notify.windows.com")))
    except ValueError:
        return False


class Keys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class Subscription(BaseModel):
    endpoint: str = Field(max_length=2048)
    keys: Keys


class EndpointIn(BaseModel):
    endpoint: str = Field(max_length=2048)


@router.get("/config")
async def push_config() -> dict:
    enabled = bool(settings.vapid_public_key and settings.vapid_private_key and settings.vapid_subject)
    return {"enabled": enabled, "public_key": settings.vapid_public_key if enabled else ""}


@router.post("/subscriptions")
async def subscribe(body: Subscription, user: User = Depends(current_user),
                    db: AsyncSession = Depends(get_db)) -> dict:
    if not (await push_config())["enabled"]:
        raise HTTPException(status_code=503, detail="Push is not configured")
    await enforce_limit("push_subscribe", str(user.id), 10, 3600)
    try:
        lengths = [len(base64.urlsafe_b64decode(k + "=" * (-len(k) % 4)))
                   for k in (body.keys.p256dh, body.keys.auth)]
    except ValueError:
        lengths = []
    if not valid_endpoint(body.endpoint) or lengths != [65, 16]:
        raise HTTPException(status_code=400, detail="Invalid subscription")
    import json
    await db.execute(text("""
        INSERT INTO push_subscriptions (user_id, endpoint, subscription)
        VALUES (:uid, :endpoint, CAST(:subscription AS jsonb))
        ON CONFLICT (endpoint) DO UPDATE SET user_id = EXCLUDED.user_id, subscription = EXCLUDED.subscription
    """), {"uid": user.id, "endpoint": body.endpoint, "subscription": json.dumps(body.model_dump())})
    await db.commit()
    return {"ok": True}


@router.delete("/subscriptions")
async def unsubscribe(body: EndpointIn, user: User = Depends(current_user),
                      db: AsyncSession = Depends(get_db)) -> dict:
    await db.execute(text("DELETE FROM push_subscriptions WHERE user_id = :uid AND endpoint = :endpoint"),
                     {"uid": user.id, "endpoint": body.endpoint})
    await db.commit()
    return {"ok": True}
