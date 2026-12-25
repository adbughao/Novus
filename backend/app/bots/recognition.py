"""Refresh contribution points and award milestone badges."""
from sqlalchemy import text

from app.db import AsyncSessionLocal

BADGES = (
    ("first_steps", "First Steps", 1),
    ("contributor", "Contributor", 5),
    ("builder", "Builder", 10),
    ("researcher", "Researcher", 20),
    ("collaborator", "Collaborator", 40),
    ("mentor", "Mentor", 75),
    ("veteran", "Veteran", 150),
)


async def refresh_recognition() -> None:
    async with AsyncSessionLocal() as db:
        if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(72419003)")):
            return
        await db.execute(text("""
            UPDATE users u SET rank_points =
              5 * (SELECT count(*) FROM issues i WHERE i.author_id = u.id AND i.visibility = 'public')
              + 2 * (SELECT count(*) FROM posts p WHERE p.author_id = u.id)
              + (SELECT count(*) FROM issue_reactions r WHERE r.user_id = u.id)
            WHERE u.role = 'student' AND u.deleted_at IS NULL
        """))
        for code, name, threshold in BADGES:
            await db.execute(text("""
                INSERT INTO badges (code, name, rule)
                VALUES (:code, :name, jsonb_build_object('points', CAST(:threshold AS integer)))
                ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name, rule = EXCLUDED.rule
            """), {"code": code, "name": name, "threshold": threshold})
            await db.execute(text("""
                INSERT INTO user_badges (user_id, badge_id)
                SELECT u.id, b.id FROM users u CROSS JOIN badges b
                WHERE u.role = 'student' AND u.rank_points >= :threshold AND b.code = :code
                ON CONFLICT DO NOTHING
            """), {"threshold": threshold, "code": code})
        await db.commit()
