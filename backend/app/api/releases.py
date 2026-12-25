from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import or_, select, text, extract
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.crawler.text import plain_summary
from app.models.core import Release

router = APIRouter(prefix="/releases", tags=["releases"])


class ReleaseOut(BaseModel):
    id: int
    title: str | None
    changelog_summary: str | None
    url: str
    published_at: datetime | None
    tags: list[str]
    domain: str | None


@router.get("", response_model=list[ReleaseOut])
async def list_releases(
    domain: str | None = None,
    q: str | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    source: int | None = None,
    tag: str | None = None,
    year: int | None = Query(default=None, ge=1900, le=2100),
    sort: str = Query(default="relevant", pattern="^(relevant|recent)$"),
    db: AsyncSession = Depends(get_db),
) -> list[ReleaseOut]:
    stmt = select(Release)
    if source == 0:
        stmt = stmt.where(text("releases.submitted_by IS NOT NULL"))
    elif source is not None:
        stmt = stmt.where(Release.source_id == source)
    if tag:
        stmt = stmt.where(
            text("EXISTS (SELECT 1 FROM unnest(releases.tags) t WHERE lower(t) = lower(:tag))")
            .bindparams(tag=tag.strip())
        )
    if year:
        stmt = stmt.where(extract("year", Release.published_at) == year)
    if domain:
        stmt = stmt.where(Release.domain == domain)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Release.title.ilike(pattern), Release.changelog_summary.ilike(pattern)))
    stmt = stmt.order_by(*([text("releases.audience_score DESC")] if sort == "relevant" else []),
                         Release.published_at.desc().nulls_last(), Release.id.desc()).offset(offset).limit(limit)

    result = await db.execute(stmt)
    return [
        ReleaseOut(
            id=r.id,
            title=r.title,
            changelog_summary=plain_summary(r.changelog_summary),
            url=r.url,
            published_at=r.published_at,
            tags=r.tags or [],
            domain=r.domain,
        )
        for r in result.scalars().all()
    ]
