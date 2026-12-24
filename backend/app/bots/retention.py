"""Remove expired presence and chat records."""
from sqlalchemy import text

from app.db import AsyncSessionLocal


async def purge_expired() -> None:
    async with AsyncSessionLocal() as db:
        if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(72419005)")):
            return
        await db.execute(text("DELETE FROM presence_log WHERE entered_at < now() - interval '14 days'"))
        await db.execute(text("DELETE FROM chat_messages WHERE created_at < now() - interval '30 days'"))
        await db.commit()
