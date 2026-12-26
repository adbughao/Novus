from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.api.issues import IssueCreateIn, IssueOut, create_issue
from app.db import get_db
from app.models.core import User
from app.moderation.filters import contains_link, contains_profanity, is_new_account
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/channels", tags=["channels"])


class ChannelCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=64)
    topic: str | None = None
    is_private: bool = False


class ChatMessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=1000)


class InviteIn(BaseModel):
    username: str = Field(min_length=1, max_length=100)


class ModerateIn(InviteIn):
    action: str = Field(pattern="^(mute|kick|ban|restore|moderator|member)$")


class ChannelSettingsIn(BaseModel):
    chat_enabled: bool
    hall_enabled: bool
    slow_mode_seconds: int = Field(default=0, ge=0, le=3600)
    retention_days: int = Field(default=30, ge=1, le=30)


class ConvertPostIn(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    body: str = Field(min_length=1, max_length=4000)
    consent: bool


async def channel_authority(db: AsyncSession, cid: int, user: User, *, owner_only: bool = False) -> bool:
    owner = await db.scalar(text("SELECT created_by FROM channels WHERE id = :cid"), {"cid": cid})
    if user.role == "admin" or (owner is not None and owner == user.id):
        return True
    if owner_only:
        return False
    return bool(await db.scalar(text("""
        SELECT 1 FROM channel_members WHERE channel_id = :cid AND user_id = :uid
          AND role = 'moderator' AND status = 'active'
    """), {"cid": cid, "uid": user.id}))


@router.post("/{cid}/posts/{post_id}/issue", status_code=201)
async def convert_post(cid: int, post_id: int, body: ConvertPostIn,
                       user: User = Depends(current_user),
                       db: AsyncSession = Depends(get_db)) -> IssueOut:
    if not body.consent:
        raise HTTPException(status_code=400, detail="Explicit consent required")
    await require_channel_access(db, cid, user)
    post = (await db.execute(text("""
        SELECT p.author_id, c.is_private FROM posts p JOIN channels c ON c.id = p.channel_id
        WHERE p.id = :pid AND p.channel_id = :cid
    """), {"pid": post_id, "cid": cid})).mappings().one_or_none()
    if not post or post["author_id"] != user.id or post["is_private"]:
        raise HTTPException(status_code=403, detail="Only authors of public channel posts may convert them")
    return await create_issue(
        IssueCreateIn(title=body.title, body=body.body, is_anonymous=True), user, db
    )


@router.patch("/{cid}/settings")
async def channel_settings(cid: int, body: ChannelSettingsIn, user: User = Depends(current_user),
                           db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    if not await channel_authority(db, cid, user, owner_only=True):
        raise HTTPException(status_code=403, detail="Channel owner required")
    await db.execute(text("""
        UPDATE channels SET chat_enabled = :chat, hall_enabled = :hall,
          slow_mode_seconds = :slow, retention_days = :retention WHERE id = :cid
    """), {"chat": body.chat_enabled, "hall": body.hall_enabled,
           "slow": body.slow_mode_seconds, "retention": body.retention_days, "cid": cid})
    await db.commit()
    return {"ok": True}


@router.delete("/{cid}/messages/{message_id}")
async def delete_message(cid: int, message_id: int, user: User = Depends(current_user),
                         db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    if not await channel_authority(db, cid, user):
        raise HTTPException(status_code=403, detail="Channel moderator required")
    found = await db.scalar(text("""
        UPDATE chat_messages SET deleted_at = now()
        WHERE id = :mid AND channel_id = :cid AND deleted_at IS NULL RETURNING id
    """), {"mid": message_id, "cid": cid})
    if not found:
        raise HTTPException(status_code=404, detail="Message not found")
    await db.execute(text("""
        INSERT INTO audit_log (actor_id, action, target) VALUES (:uid, 'message_delete', :target)
    """), {"uid": user.id, "target": str(message_id)})
    await db.commit()
    return {"ok": True}


async def require_can_post(db: AsyncSession, cid: int, user: User) -> None:
    muted = await db.scalar(text("""
        SELECT 1 FROM channel_members WHERE channel_id = :cid AND user_id = :uid
        AND (status IN ('banned', 'kicked') OR muted_until > now())
    """), {"cid": cid, "uid": user.id})
    if muted:
        raise HTTPException(status_code=403, detail="Channel posting restricted")


@router.patch("/{cid}/moderation")
async def moderate_member(cid: int, body: ModerateIn, user: User = Depends(current_user),
                          db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    owner = await db.scalar(text("SELECT created_by FROM channels WHERE id = :cid"), {"cid": cid})
    if not await channel_authority(db, cid, user, owner_only=body.action in {"moderator", "member"}):
        raise HTTPException(status_code=403, detail="Channel moderator required")
    target = await db.scalar(text("SELECT id FROM users WHERE username = :name AND deleted_at IS NULL"),
                             {"name": body.username.strip()})
    if not target or target == owner:
        raise HTTPException(status_code=400, detail="Invalid member")
    if body.action in {"moderator", "member"}:
        found = await db.scalar(text("""
            UPDATE channel_members SET role = :role WHERE channel_id = :cid AND user_id = :uid
              AND status = 'active' RETURNING user_id
        """), {"role": body.action, "cid": cid, "uid": target})
        if not found:
            raise HTTPException(status_code=400, detail="Invite the member first")
        await db.commit()
        return {"ok": True}
    status = {"kick": "kicked", "ban": "banned"}.get(body.action, "active")
    await db.execute(text("""
        INSERT INTO channel_members (channel_id, user_id, status, muted_until)
        VALUES (:cid, :uid, :status, CASE WHEN :mute THEN now() + interval '1 hour' ELSE NULL END)
        ON CONFLICT (channel_id, user_id) DO UPDATE SET
          status = EXCLUDED.status, muted_until = EXCLUDED.muted_until
    """), {"cid": cid, "uid": target, "status": status, "mute": body.action == "mute"})
    await db.execute(text("""
        INSERT INTO audit_log (actor_id, action, target) VALUES (:uid, :action, :target)
    """), {"uid": user.id, "action": f"channel_{body.action}", "target": f"{cid}:{target}"})
    await db.commit()
    return {"ok": True}


@router.get("/{cid}/members")
async def list_members(cid: int, user: User = Depends(current_user),
                       db: AsyncSession = Depends(get_db)) -> list[dict]:
    channel = await require_channel_access(db, cid, user)
    owner_id = channel["created_by"]
    rows = await db.execute(text("""
        SELECT u.username, u.avatar, u.is_bot,
          CASE WHEN u.id = :owner THEN 'owner' ELSE COALESCE(m.role, 'member') END AS role
        FROM channel_members m
        JOIN users u ON u.id = m.user_id
        WHERE m.channel_id = :cid AND m.status = 'active' AND u.deleted_at IS NULL AND NOT u.banned
        UNION
        SELECT u.username, u.avatar, u.is_bot, 'owner' AS role
        FROM users u WHERE u.id = :owner AND u.deleted_at IS NULL
        ORDER BY username LIMIT 100
    """), {"cid": cid, "owner": owner_id})
    return [dict(r) for r in rows.mappings()]


@router.post("/{cid}/members")
async def invite_member(cid: int, body: InviteIn, user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    owner = await db.scalar(text("SELECT created_by FROM channels WHERE id = :cid"), {"cid": cid})
    if owner != user.id:
        raise HTTPException(status_code=403, detail="Channel owner required")
    target = await db.scalar(text("SELECT id FROM users WHERE username = :name AND deleted_at IS NULL"),
                             {"name": body.username.strip()})
    if not target:
        raise HTTPException(status_code=404, detail="Student not found")
    await db.execute(text("""
        INSERT INTO channel_members (channel_id, user_id) VALUES (:cid, :uid)
        ON CONFLICT (channel_id, user_id) DO UPDATE SET status = 'active'
    """), {"cid": cid, "uid": target})
    await db.commit()
    return {"ok": True}


@router.get("/{cid}/posts")
async def list_posts(cid: int, user: User = Depends(current_user),
                     db: AsyncSession = Depends(get_db)) -> list[dict]:
    await require_channel_access(db, cid, user)
    rows = await db.execute(text("""
        SELECT p.id, p.body, p.created_at, p.is_anonymous, u.username, u.is_bot
        FROM posts p LEFT JOIN users u ON u.id = p.author_id
        WHERE p.channel_id = :cid AND p.parent_id IS NULL
          AND NOT EXISTS (SELECT 1 FROM user_blocks b WHERE
            (b.blocker_id = :uid AND b.blocked_id = p.author_id) OR
            (b.blocked_id = :uid AND b.blocker_id = p.author_id))
        ORDER BY p.id DESC LIMIT 100
    """), {"cid": cid, "uid": user.id})
    return [{**dict(r), "username": None if r["is_anonymous"] else r["username"]} for r in rows.mappings()]


@router.post("/{cid}/posts", status_code=201)
async def create_post(cid: int, body: ChatMessageIn, user: User = Depends(current_user),
                      db: AsyncSession = Depends(get_db)) -> dict:
    await require_channel_access(db, cid, user)
    await require_can_post(db, cid, user)
    if user.role != "admin" and is_new_account(user.created_at):
        await enforce_limit("posts_new", str(user.id), 3, 3600)
        if contains_link(body.body):
            raise HTTPException(status_code=403, detail="New accounts under 24 hours cannot post links yet")
    else:
        await enforce_limit("posts", str(user.id), 20, 60)
    if contains_profanity(body.body):
        raise HTTPException(status_code=400, detail="Content blocked by moderation filter")
    pid = await db.scalar(text("""
        INSERT INTO posts (channel_id, author_id, body) VALUES (:cid, :uid, :body) RETURNING id
    """), {"cid": cid, "uid": user.id, "body": body.body.strip()})
    await db.commit()
    return {"id": pid}


@router.get("")
async def list_channels(user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)) -> list[dict]:
    res = await db.execute(
        text(
            """
            SELECT id, name, topic, is_private, chat_enabled, hall_enabled, slow_mode_seconds, retention_days
            FROM channels
            WHERE is_private = false OR created_by = :uid OR id IN
              (SELECT channel_id FROM channel_members WHERE user_id = :uid AND status = 'active')
            ORDER BY id ASC
            """
        ), {"uid": user.id}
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
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    await require_channel_access(db, cid, user)
    res = await db.execute(
        text(
            """
            SELECT id, channel_id, author_id, body, created_at
            FROM chat_messages m
            WHERE channel_id = :cid AND deleted_at IS NULL AND id > :after
              AND NOT EXISTS (SELECT 1 FROM user_blocks b WHERE
                (b.blocker_id = :uid AND b.blocked_id = m.author_id) OR
                (b.blocked_id = :uid AND b.blocker_id = m.author_id))
            ORDER BY id ASC
            LIMIT :limit
            """
        ),
        {"cid": cid, "after": after, "limit": limit, "uid": user.id},
    )
    return [dict(row) for row in res.mappings().all()]


@router.post("/{cid}/messages", status_code=201)
async def post_message(
    cid: int,
    body: ChatMessageIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    channel = await require_channel_access(db, cid, user)
    await require_can_post(db, cid, user)
    # Chat limits: 1 message per 2 seconds, 20 per minute (10 per minute for day-one accounts).
    await enforce_limit("chat_burst", str(user.id), 1, 2)
    is_day_one = user.role != "admin" and is_new_account(user.created_at)
    await enforce_limit("chat", str(user.id), 10 if is_day_one else 20, 60)
    if is_day_one and contains_link(body.body):
        raise HTTPException(status_code=403, detail="New accounts under 24 hours cannot post links in chat yet")
    if not channel["chat_enabled"]:
        raise HTTPException(status_code=403, detail="Chat is disabled")
    slow = channel["slow_mode_seconds"]
    if slow:
        # Serialize sends by this student in this channel within the transaction.
        await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                         {"key": f"chat:{cid}:{user.id}"})
        recent = await db.scalar(text("""
            SELECT 1 FROM chat_messages WHERE channel_id = :cid AND author_id = :uid
              AND created_at > now() - make_interval(secs => :seconds) LIMIT 1
        """), {"cid": cid, "uid": user.id, "seconds": slow})
        if recent:
            raise HTTPException(status_code=429, detail="Channel slow mode is active")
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


async def require_channel_access(db: AsyncSession, cid: int, user: User) -> dict:
    result = await db.execute(text("""
        SELECT id, is_private, chat_enabled, created_by, slow_mode_seconds FROM channels WHERE id = :cid
    """), {"cid": cid})
    channel = result.mappings().one_or_none()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    blocked = await db.scalar(text("""
        SELECT 1 FROM channel_members WHERE channel_id = :cid AND user_id = :uid
        AND status IN ('banned', 'kicked')
    """), {"cid": cid, "uid": user.id})
    if blocked:
        raise HTTPException(status_code=403, detail="Channel access restricted")
    if channel["is_private"] and channel["created_by"] != user.id:
        member = await db.scalar(text("""
            SELECT 1 FROM channel_members WHERE channel_id = :cid AND user_id = :uid AND status = 'active'
        """), {"cid": cid, "uid": user.id})
        if not member:
            raise HTTPException(status_code=403, detail="Channel membership required")
    return dict(channel)
