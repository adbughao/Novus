from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models.core import Paper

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
    db: AsyncSession = Depends(get_db),
) -> list[PaperOut]:
    if origin == "campus" and not settings.feature_campus_tab:
        return []

    # Never expose restricted papers on the public endpoint.
    stmt = select(Paper).where(Paper.origin == origin, Paper.access_level == "public")
    if q:
        stmt = stmt.where(Paper.title.ilike(f"%{q.strip()}%"))
    stmt = stmt.order_by(Paper.year.desc().nulls_last(), Paper.id.desc()).limit(limit)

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
