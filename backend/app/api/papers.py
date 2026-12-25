from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.api.auth import optional_user
from app.db import get_db
from app.models.core import Paper, User

router = APIRouter(prefix="/papers", tags=["papers"])


class PaperOut(BaseModel):
    id: int
    origin: str
    title: str
    authors: list[str]
    institution_name: str | None
    department: str | None
    year: int | None
    abstract: str | None
    keywords: list[str]
    url: str
    open_access: bool | None
    access_level: str


@router.get("", response_model=list[PaperOut])
async def list_papers(
    origin: str = Query(default="outside", pattern="^(outside|campus)$"),
    q: str | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    source: int | None = None,
    tag: str | None = None,
    year: int | None = Query(default=None, ge=1900, le=2100),
    sort: str = Query(default="relevant", pattern="^(relevant|recent)$"),
    user: User | None = Depends(optional_user),
    db: AsyncSession = Depends(get_db),
) -> list[PaperOut]:
    if origin == "campus" and not settings.feature_campus_tab:
        return []

    allowed = Paper.access_level == "public"
    if origin == "campus" and user and user.email_verified and user.institution_id is not None:
        allowed = or_(allowed, (Paper.access_level == "campus_only") &
                      (Paper.institution_id == user.institution_id))
    stmt = select(Paper).where(Paper.origin == origin, allowed)
    if source == 0:
        stmt = stmt.where(text("papers.submitted_by IS NOT NULL"))
    elif source is not None:
        stmt = stmt.where(Paper.source_id == source)
    if tag:
        stmt = stmt.where(
            text("EXISTS (SELECT 1 FROM unnest(papers.keywords) t WHERE lower(t) = lower(:tag))")
            .bindparams(tag=tag.strip())
        )
    if year:
        stmt = stmt.where(Paper.year == year)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Paper.title.ilike(pattern), Paper.abstract.ilike(pattern)))
    stmt = stmt.order_by(*([text("papers.audience_score DESC")] if sort == "relevant" else []),
                         Paper.year.desc().nulls_last(), Paper.id.desc()).offset(offset).limit(limit)

    result = await db.execute(stmt)
    return [
        PaperOut(
            id=p.id,
            origin=p.origin,
            title=p.title,
            authors=p.authors or [],
            institution_name=p.institution_name,
            department=p.department,
            year=p.year,
            abstract=p.abstract,
            keywords=p.keywords or [],
            url=p.url,
            open_access=p.open_access,
            access_level=p.access_level,
        )
        for p in result.scalars().all()
    ]
