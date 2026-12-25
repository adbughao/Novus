"""Public discovery, source filters and time-bounded rankings."""
import random

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.matches import relevance
from app.crawler.text import plain_summary
from app.db import get_db
from app.api.auth import current_user
from app.models.core import User
from fastapi import HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/discovery", tags=["discovery"])


@router.get("/sources")
async def sources(db: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await db.execute(text("SELECT id, name, kind FROM sources WHERE enabled ORDER BY name"))
    return [dict(r) for r in rows.mappings()]


async def public_candidates(db):
    rows = await db.execute(text("""
      SELECT 'release' AS kind, r.id, r.title, r.url, r.changelog_summary AS summary
        FROM (SELECT * FROM releases ORDER BY id DESC LIMIT 400) r
      UNION ALL
      SELECT 'paper', p.id, p.title, p.url, left(p.abstract, 500)
        FROM (SELECT * FROM papers WHERE access_level = 'public' AND origin = 'outside'
              ORDER BY id DESC LIMIT 400) p
      UNION ALL
      SELECT 'post', p.id, left(p.body, 160), '/?profile=' || p.author_name, left(p.body, 500)
        FROM (SELECT p.*,u.username AS author_name FROM posts p JOIN channels c ON c.id = p.channel_id
              JOIN users u ON u.id = p.author_id
              WHERE NOT c.is_private AND NOT p.is_anonymous AND NOT u.is_bot
                AND u.deleted_at IS NULL AND NOT u.banned
              ORDER BY p.id DESC LIMIT 200) p
      UNION ALL
      SELECT 'student_post', p.id, left(p.body, 160), '/?profile=' || p.author_name, left(p.body, 500)
        FROM (SELECT p.*,u.username AS author_name FROM social_posts p JOIN users u ON u.id = p.author_id
              WHERE p.audience = 'public' AND p.deleted_at IS NULL AND u.deleted_at IS NULL AND NOT u.banned
              ORDER BY p.id DESC LIMIT 200) p
      UNION ALL
      SELECT 'proposal', p.id, p.title, '/?publicProposal=' || p.id, p.summary
        FROM (SELECT * FROM proposals WHERE visibility='public' ORDER BY id DESC LIMIT 200) p
    """))
    return [dict(r) for r in rows.mappings()]


@router.get("/random")
async def random_discovery(db: AsyncSession = Depends(get_db)) -> dict:
    issues = (await db.execute(text("""
        SELECT id, title, pain_point FROM issues WHERE visibility = 'public'
        ORDER BY id DESC LIMIT 500
    """))).mappings().all()
    if not issues:
        return {"issue": None, "solutions": []}
    candidates = await public_candidates(db)
    # Sample several issues and prefer one with evidence of a related solution.
    choices = random.sample(list(issues), min(12, len(issues)))
    semantic_rows = await db.execute(text("""SELECT issue_id,target_type,target_id,score FROM matches
      WHERE issue_id=ANY(CAST(:ids AS bigint[]))"""), {"ids": [i["id"] for i in choices]})
    semantic = {(r["issue_id"], r["target_type"], r["target_id"]): r["score"]
                for r in semantic_rows.mappings()}
    ranked = []
    for issue in choices:
        query = f"{issue['title']} {issue['pain_point'] or ''}"
        matches = []
        for c in candidates:
            keyword = relevance(query, f"{c['title']} {c['summary'] or ''}")
            similarity = semantic.get((issue["id"], c["kind"], c["id"]))
            score = max(keyword, similarity or 0)
            matches.append({**c, "summary": plain_summary(c["summary"], 300), "score": round(score, 3),
                            "method": "semantic" if similarity and similarity > keyword else "keyword"})
        matches = sorted((m for m in matches if m["score"] >= 0.18),
                         key=lambda m: m["score"], reverse=True)[:5]
        ranked.append((matches[0]["score"] if matches else 0, issue, matches))
    _, issue, matches = max(ranked, key=lambda row: row[0])
    return {"issue": dict(issue), "solutions": matches, "method": "indexed similarity"}


@router.get("/archive")
async def archive(month: str = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
                  db: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await db.execute(text("""
      SELECT id, title, report_count FROM issues
      WHERE visibility = 'public' AND first_seen >= to_date(:month, 'YYYY-MM')
        AND first_seen < to_date(:month, 'YYYY-MM') + interval '1 month'
      ORDER BY report_count DESC, id DESC LIMIT 50
    """), {"month": month})
    return [dict(r) for r in rows.mappings()]


@router.get("/top")
async def top(period: str = Query(default="week", pattern="^(day|week|month)$"),
              db: AsyncSession = Depends(get_db)) -> dict:
    enabled = await db.scalar(text("SELECT value FROM feed_settings WHERE key='leaderboard_enabled'"))
    if not enabled:
        return {"enabled": False, "items": []}
    days = {"day": 1, "week": 7, "month": 30}[period]
    rows = await db.execute(text("""
      WITH scores AS (
        SELECT kind,item_id,count(*) AS score FROM engagement_events
        WHERE created_at >= now() - (:days * interval '1 day') GROUP BY kind,item_id
      ), items AS (
        SELECT 'issues' AS kind,id,title,author_id AS owner_id FROM issues WHERE visibility='public'
        UNION ALL SELECT 'releases',id,title,submitted_by FROM releases
        UNION ALL SELECT 'papers',id,title,submitted_by FROM papers WHERE access_level='public' AND origin='outside'
        UNION ALL SELECT 'proposals',id,title,user_id FROM proposals WHERE visibility='public'
        UNION ALL SELECT 'posts',id,left(body,100),author_id FROM social_posts WHERE audience='public' AND deleted_at IS NULL
      ), ranked AS (
        SELECT i.kind,i.id,i.title,s.score,row_number() OVER (PARTITION BY i.kind ORDER BY s.score DESC,i.id DESC) AS rank
        FROM scores s JOIN items i ON i.kind=s.kind AND i.id=s.item_id
      )
      SELECT kind,id,title,score FROM ranked WHERE rank <= 50 ORDER BY score DESC,id DESC
    """), {"days": days})
    accounts = await db.execute(text("""
      WITH owned AS (
        SELECT 'issues' AS kind,id,author_id AS uid FROM issues WHERE visibility='public'
        UNION ALL SELECT 'releases',id,submitted_by FROM releases
        UNION ALL SELECT 'papers',id,submitted_by FROM papers WHERE access_level='public'
        UNION ALL SELECT 'proposals',id,user_id FROM proposals WHERE visibility='public'
        UNION ALL SELECT 'posts',id,author_id FROM social_posts WHERE audience='public' AND deleted_at IS NULL
      ), received AS (
        SELECT o.uid,count(*) AS score FROM engagement_events e JOIN owned o
          ON o.kind=e.kind AND o.id=e.item_id
        WHERE e.created_at >= now() - (:days * interval '1 day') AND e.user_id <> o.uid
        GROUP BY o.uid
      )
      SELECT u.username,u.rank_points,u.avatar,coalesce(r.score,0) AS score FROM users u
      JOIN user_settings s ON s.user_id=u.id AND s.leaderboard_visible
      LEFT JOIN received r ON r.uid=u.id
      WHERE NOT u.is_bot AND NOT u.banned AND u.deleted_at IS NULL AND u.role='student'
      ORDER BY score DESC,u.rank_points DESC LIMIT 50
    """), {"days": days})
    return {"enabled": True, "items": [dict(r) for r in rows.mappings()],
            "accounts": [dict(r) for r in accounts.mappings()]}


class LeaderboardSetting(BaseModel):
    enabled: bool


@router.get("/proposals")
async def public_proposals(limit: int = Query(default=5, ge=1, le=50),
                           db: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await db.execute(text("""
      SELECT p.id, p.title, p.summary, p.feasibility_score, u.username
      FROM proposals p JOIN users u ON u.id = p.user_id
      WHERE p.visibility = 'public' AND u.deleted_at IS NULL AND NOT u.banned
      ORDER BY p.created_at DESC, p.id DESC LIMIT :limit
    """), {"limit": limit})
    return [dict(r) for r in rows.mappings()]


@router.get("/testimonials")
async def testimonials(db: AsyncSession = Depends(get_db)):
    rows = await db.execute(text("""SELECT f.id,f.body FROM feedback f JOIN users u ON u.id=f.user_id
      WHERE f.testimonial_consent AND f.testimonial_approved AND u.deleted_at IS NULL AND NOT u.banned
      ORDER BY f.id DESC LIMIT 5"""))
    return [dict(r) for r in rows.mappings()]


@router.patch("/top")
async def set_top(body: LeaderboardSetting, user: User = Depends(current_user),
                  db: AsyncSession = Depends(get_db)):
    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    await db.execute(text("UPDATE feed_settings SET value=:v WHERE key='leaderboard_enabled'"), {"v": body.enabled})
    await db.execute(text("INSERT INTO audit_log(actor_id,action,target) VALUES (:uid,'leaderboard_setting',:v)"),
                     {"uid": user.id, "v": str(body.enabled)})
    await db.commit()
    return {"enabled": body.enabled}
