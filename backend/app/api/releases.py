from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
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
    db: AsyncSession = Depends(get_db),
) -> list[ReleaseOut]:
    stmt = select(Release)
    if domain:
        stmt = stmt.where(Release.domain == domain)
    if q:
        stmt = stmt.where(Release.title.ilike(f"%{q.strip()}%"))
    stmt = stmt.order_by(Release.published_at.desc().nulls_last(), Release.id.desc()).limit(limit)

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
