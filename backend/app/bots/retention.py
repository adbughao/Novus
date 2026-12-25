"""Remove expired presence and chat records."""
from sqlalchemy import text

from app.db import AsyncSessionLocal


async def purge_expired() -> None:
    async with AsyncSessionLocal() as db:
        if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(72419005)")):
            return
        await db.execute(text("DELETE FROM presence_log WHERE entered_at < now() - interval '14 days'"))
        await db.execute(text("""
            DELETE FROM chat_messages m USING channels c
            WHERE m.channel_id = c.id AND m.created_at < now() - make_interval(days => c.retention_days)
        """))
        await db.execute(text("DELETE FROM lab_visit_daily WHERE day < current_date - 90"))
        await db.commit()
