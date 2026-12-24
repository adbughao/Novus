from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User
from app.moderation.filters import contains_profanity

router = APIRouter(prefix="/channels", tags=["channels"])


class ChannelCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=64)
    topic: str | None = None
    is_private: bool = False


class ChatMessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=1000)


@router.get("")
async def list_channels(db: AsyncSession = Depends(get_db)) -> list[dict]:
    res = await db.execute(
        text(
            """
            SELECT id, name, topic, is_private, chat_enabled, hall_enabled, slow_mode_seconds
            FROM channels
            WHERE is_private = false
            ORDER BY id ASC
            """
        )
    )
    return [dict(row) for row in res.mappings().all()]


@router.post("", status_code=201)
async def create_channel(
    body: ChannelCreateIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if contains_profanity(f"{body.name} {body.topic or ''}"):
        raise HTTPException(status_code=400, detail="Content blocked by moderation filter")
    res = await db.execute(
        text(
            """
            INSERT INTO channels (name, topic, is_private, created_by)
            VALUES (:name, :topic, :is_private, :created_by)
            RETURNING id, name, topic, is_private, chat_enabled, hall_enabled
            """
        ),
        {
            "name": body.name.strip(),
            "topic": body.topic,
            "is_private": body.is_private,
            "created_by": user.id,
        },
    )
    row = dict(res.mappings().one())
    await db.commit()
    return row


@router.get("/{cid}/messages")
async def list_messages(
    cid: int,
    after: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    res = await db.execute(
        text(
            """
            SELECT id, channel_id, author_id, body, created_at
            FROM chat_messages
            WHERE channel_id = :cid AND deleted_at IS NULL AND id > :after
            ORDER BY id ASC
            LIMIT :limit
            """
        ),
        {"cid": cid, "after": after, "limit": limit},
    )
    return [dict(row) for row in res.mappings().all()]


@router.post("/{cid}/messages", status_code=201)
async def post_message(
    cid: int,
    body: ChatMessageIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if contains_profanity(body.body):
        raise HTTPException(status_code=400, detail="Content blocked by moderation filter")
    res = await db.execute(
        text(
            """
            INSERT INTO chat_messages (channel_id, author_id, body)
            VALUES (:cid, :uid, :body)
            RETURNING id, channel_id, author_id, body, created_at
            """
        ),
        {"cid": cid, "uid": user.id, "body": body.body.strip()},
    )
    row = dict(res.mappings().one())
    await db.commit()
    return row
