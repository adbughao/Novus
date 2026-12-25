"""Authenticated, short-lived Lab positions shared through Valkey."""
import asyncio
import json
import uuid
from urllib.parse import urlsplit

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select, text

from app.api.auth import COOKIE_NAME
from app.api.labs import can_visit
from app.config import settings
from app.db import AsyncSessionLocal
from app.models.core import User
import redis.asyncio as redis

router = APIRouter(prefix="/live", tags=["live labs"])


class PositionIn(BaseModel):
    x: float = Field(ge=0, le=100, allow_inf_nan=False)
    y: float = Field(ge=0, le=100, allow_inf_nan=False)
    invisible: bool = True


@router.websocket("/labs/{username}")
async def live_lab(socket: WebSocket, username: str) -> None:
    origin = socket.headers.get("origin", "")
    if not origin or urlsplit(origin).netloc != socket.headers.get("host"):
        await socket.close(code=1008)
        return
    try:
        payload = jwt.decode(socket.cookies.get(COOKIE_NAME, ""), settings.jwt_secret, algorithms=["HS256"])
        if payload.get("type", "access") != "access":
            raise ValueError("Invalid token")
        uid = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        await socket.close(code=1008)
        return

    async def access():
        async with AsyncSessionLocal() as db:
            user = await db.scalar(select(User).where(User.id == uid, User.deleted_at.is_(None)))
            owner = await db.scalar(select(User).where(User.username == username, User.deleted_at.is_(None)))
            if not user or not owner or user.is_bot:
                return None
            lab = (await db.execute(text("""
                SELECT access, show_visitor_avatars, skin_id FROM labs WHERE user_id = :uid
            """), {"uid": owner.id})).mappings().one_or_none()
            if not await can_visit(db, owner.id, user, lab["access"] if lab else "everyone"):
                return None
            return (str(owner.id), user.username, lab["show_visitor_avatars"] if lab else True,
                    lab["skin_id"] if lab else None, user.avatar or {})

    info = await access()
    if not info:
        await socket.close(code=1008)
        return
    owner_id, name, show, skin_id, avatar = info
    key = f"lab-live:{owner_id}:{uuid.uuid4()}"
    client = redis.from_url(settings.valkey_url, decode_responses=True)
    await socket.accept()
    position = PositionIn(x=50, y=75)
    counted = False
    try:
        while True:
            # Recheck access so revocation takes effect during a live visit.
            info = await access()
            if not info:
                await socket.close(code=1008)
                return
            _, name, show, skin_id, avatar = info
            try:
                raw = await asyncio.wait_for(socket.receive_text(), timeout=2)
                if len(raw) > 1024:
                    await socket.close(code=1009)
                    return
                position = PositionIn.model_validate_json(raw)
            except TimeoutError:
                pass
            except ValidationError:
                await socket.close(code=1008)
                return
            if not counted and not position.invisible and str(uid) != owner_id:
                async with AsyncSessionLocal() as db:
                    await db.execute(text("""
                        INSERT INTO lab_visit_daily (owner_id, day, visits) VALUES (:owner, current_date, 1)
                        ON CONFLICT (owner_id, day) DO UPDATE SET visits = lab_visit_daily.visits + 1
                    """), {"owner": uuid.UUID(owner_id)})
                    await db.commit()
                counted = True
            if position.invisible or (not show and str(uid) != owner_id):
                await client.delete(key)
            else:
                await client.setex(key, 15, json.dumps({
                    "user_id": str(uid), "username": name, "x": position.x, "y": position.y,
                    "skin_id": skin_id, "avatar": avatar,
                }))
            people = []
            async for item_key in client.scan_iter(match=f"lab-live:{owner_id}:*"):
                value = await client.get(item_key)
                if value:
                    person = json.loads(value)
                    if show or person["user_id"] == owner_id:
                        people.append(person)
            await socket.send_json({"people": people, "owner_id": owner_id})
            # Bound database checks and traffic for rapid pointer events.
            await asyncio.sleep(0.25)
    except WebSocketDisconnect:
        pass
    finally:
        await client.delete(key)
        await client.aclose()
