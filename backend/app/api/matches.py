import re
from collections import Counter
from math import sqrt

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models.core import Issue, Paper, Release
from app.matching.match import classify_solution_kind

router = APIRouter(prefix="/matches", tags=["matches"])
STOP_WORDS = {"the", "and", "for", "with", "that", "this", "from", "how", "into", "a", "an", "to", "of", "in"}


def relevance(a: str, b: str) -> float:
    def tokens(value: str) -> Counter:
        return Counter(w for w in re.findall(r"[a-z0-9]+", value.lower()) if w not in STOP_WORDS)
    x, y = tokens(a), tokens(b)
    norm = sqrt(sum(v * v for v in x.values()) * sum(v * v for v in y.values()))
    return sum(v * y[k] for k, v in x.items()) / norm if norm else 0.0


@router.get("/issues/{issue_id}")
async def issue_matches(issue_id: int, db: AsyncSession = Depends(get_db)) -> list[dict]:
    issue = await db.scalar(select(Issue).where(Issue.id == issue_id, Issue.visibility == "public"))
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    releases = (await db.scalars(select(Release).order_by(Release.id.desc()).limit(300))).all()
    papers = (await db.scalars(select(Paper).where(Paper.access_level == "public")
                              .order_by(Paper.id.desc()).limit(300))).all()
    query = f"{issue.title} {issue.pain_point or ''}"
    results = []
    for kind, rows in (("release", releases), ("paper", papers)):
        for row in rows:
            score = relevance(query, row.title or "")
            if score < 0.15:
                continue
            results.append({"id": row.id, "title": row.title, "url": row.url,
                "score": round(score, 3), "kind": classify_solution_kind(
                    row.title or "", published_at=row.published_at if kind == "release" else None,
                    is_preprint=kind == "paper"),
                "target_type": kind, "verified_by": "keyword_score"})
    return sorted(results, key=lambda r: r["score"], reverse=True)[:10]
