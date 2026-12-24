from datetime import UTC, datetime
import hashlib

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models.core import Issue
from app.moderation.filters import contains_profanity

router = APIRouter(prefix="/issues", tags=["issues"])


class IssueCreateIn(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    pain_point: str | None = None
    body: str | None = None
    domain: str = "software"
    tags: list[str] = Field(default_factory=list)
    is_anonymous: bool = False


class IssueOut(BaseModel):
    id: int
    title: str
    pain_point: str | None
    body: str | None
    status: str
    domain: str | None
    tags: list[str]
    report_count: int
    is_anonymous: bool
    first_seen: datetime | None
    last_seen: datetime | None


def _to_out(issue: Issue) -> IssueOut:
    return IssueOut(
        id=issue.id,
        title=issue.title,
        pain_point=issue.pain_point,
        body=issue.body,
        status=issue.status,
        domain=issue.domain,
        tags=issue.tags or [],
        report_count=issue.report_count,
        is_anonymous=issue.is_anonymous,
        first_seen=issue.first_seen,
        last_seen=issue.last_seen,
    )


@router.get("", response_model=list[IssueOut])
async def list_issues(
    domain: str | None = None,
    status: str | None = None,
    q: str | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[IssueOut]:
    stmt = select(Issue).where(Issue.visibility == "public")
    if domain:
        stmt = stmt.where(Issue.domain == domain)
    if status:
        stmt = stmt.where(Issue.status == status)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Issue.title.ilike(pattern), Issue.pain_point.ilike(pattern)))
    stmt = stmt.order_by(Issue.report_count.desc(), Issue.id.desc()).limit(limit)

    result = await db.execute(stmt)
    return [_to_out(row) for row in result.scalars().all()]


@router.get("/{issue_id}", response_model=IssueOut)
async def get_issue(issue_id: int, db: AsyncSession = Depends(get_db)) -> IssueOut:
    result = await db.execute(
        select(Issue).where(Issue.id == issue_id, Issue.visibility == "public")
    )
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    return _to_out(issue)


@router.post("", response_model=IssueOut, status_code=201)
async def create_issue(body: IssueCreateIn, db: AsyncSession = Depends(get_db)) -> IssueOut:
    combined = f"{body.title} {body.pain_point or ''} {body.body or ''}"
    if contains_profanity(combined):
        raise HTTPException(status_code=400, detail="Content blocked by moderation filter")

    content_hash = hashlib.sha256(body.title.strip().lower().encode("utf-8")).hexdigest()
    now = datetime.now(UTC)
    issue = Issue(
        title=body.title.strip(),
        pain_point=body.pain_point,
        body=body.body,
        domain=body.domain,
        tags=body.tags,
        is_anonymous=body.is_anonymous,
        visibility="public",
        report_count=1,
        first_seen=now,
        last_seen=now,
        content_hash=content_hash,
    )
    db.add(issue)
    await db.commit()
    await db.refresh(issue)
    return _to_out(issue)


@router.post("/{issue_id}/me-too", response_model=IssueOut)
async def me_too(issue_id: int, db: AsyncSession = Depends(get_db)) -> IssueOut:
    result = await db.execute(
        select(Issue).where(Issue.id == issue_id, Issue.visibility == "public")
    )
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    issue.report_count += 1
    issue.last_seen = datetime.now(UTC)
    await db.commit()
    await db.refresh(issue)
    return _to_out(issue)
