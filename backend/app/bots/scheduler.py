"""Publish a capped, source-linked digest using a labeled bot account."""
import json
import secrets

from argon2 import PasswordHasher
from sqlalchemy import text

from app.db import AsyncSessionLocal
from app.moderation.filters import contains_profanity


async def publish_digest() -> None:
    async with AsyncSessionLocal() as db:
        locked = await db.scalar(text("SELECT pg_try_advisory_xact_lock(72419001)"))
        if not locked:
            return
        uid = await db.scalar(text("SELECT id FROM users WHERE email = 'digest@novus.invalid' AND is_bot"))
        if uid is None:
            password = PasswordHasher().hash(secrets.token_urlsafe(48))
            uid = await db.scalar(text("""
                INSERT INTO users (email, username, password_hash, role, is_bot)
                VALUES ('digest@novus.invalid', 'novus_digest_bot', :password, 'bot', true)
                RETURNING id
            """), {"password": password})
            await db.execute(text("""
                INSERT INTO bots (user_id, purpose, daily_cap) VALUES (:uid, 'Daily issue digest', 1)
            """), {"uid": uid})
        bot = (await db.execute(text(
            "SELECT paused, daily_cap FROM bots WHERE user_id = :uid"
        ), {"uid": uid})).mappings().one_or_none()
        if not bot or bot["paused"]:
            return
        count = await db.scalar(text("""
            SELECT count(*) FROM posts WHERE author_id = :uid AND created_at >= date_trunc('day', now())
        """), {"uid": uid})
        if count >= bot["daily_cap"]:
            return
        recent = (await db.scalars(text("""
            SELECT body FROM posts WHERE author_id = :uid
              AND created_at > now() - interval '7 days'
        """), {"uid": uid})).all()
        last_post = await db.scalar(text("""
            SELECT max(created_at) FROM posts WHERE author_id = :uid
              AND created_at > now() - interval '2 hours'
        """), {"uid": uid})
        if last_post:
            return
        rows = (await db.execute(text("""
            SELECT DISTINCT ON (i.id) i.title, s.url
            FROM issues i JOIN issue_sources s ON s.issue_id = i.id
            WHERE i.visibility = 'public' AND s.url LIKE 'https://%'
            ORDER BY i.id DESC, s.id LIMIT 10
        """))).mappings().all()
        sources = []
        for row in rows:
            if (row["url"] not in [s["url"] for s in sources]
                and not any(row["url"] in body for body in recent)
                and not contains_profanity(row["title"])):
                sources.append(dict(row))
            if len(sources) == 3:
                break
        if len(sources) < 2:
            return
        cid = await db.scalar(text("SELECT id FROM channels WHERE is_bot_channel = true ORDER BY id LIMIT 1"))
        if cid is None:
            cid = await db.scalar(text("""
                INSERT INTO channels (name, topic, is_bot_channel, chat_enabled)
                VALUES ('Novus Digest', 'Daily source-linked discussion starters', true, false)
                RETURNING id
            """))
        body = "[BOT] Daily digest\n" + "\n".join(f"• {s['title']} — {s['url']}" for s in sources)
        body += "\nWhich problem would you investigate?"
        await db.execute(text("""
            INSERT INTO posts (channel_id, author_id, body, source_refs)
            VALUES (:cid, :uid, :body, CAST(:refs AS jsonb))
        """), {"cid": cid, "uid": uid, "body": body, "refs": json.dumps(sources)})
        await db.commit()
