from datetime import UTC, datetime, timedelta
import hashlib

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.api.auth import current_user, optional_user
from app.crawler.text import plain_summary
from app.models.core import Issue, User
from app.moderation.filters import contains_link, contains_profanity, is_new_account
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/issues", tags=["issues"])


class IssueCreateIn(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    pain_point: str | None = Field(default=None, max_length=500)
    body: str | None = Field(default=None, max_length=4000)
    domain: str = Field(default="software", pattern="^(software|hardware|both)$")
    tags: list[str] = Field(default_factory=list)
    is_anonymous: bool = False
    visibility: str = Field(default="public", pattern="^(public|unlisted|private)$")
    source_url: HttpUrl | None = None
    field: list[str] = Field(default_factory=list, max_length=10)
    course: str | None = Field(default=None, max_length=100)
    sdg: list[int] = Field(default_factory=list, max_length=17)
    difficulty: int | None = Field(default=None, ge=1, le=5)
    est_weeks: int | None = Field(default=None, ge=1, le=104)
    est_budget_php: int | None = Field(default=None, ge=0, le=10000000)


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
    source_urls: list[str] = Field(default_factory=list)
    origin: str = "web"
    field: list[str] = Field(default_factory=list)
    course: str | None = None
    sdg: list[int] = Field(default_factory=list)
    difficulty: int | None = None
    est_weeks: int | None = None
    est_budget_php: int | None = None
    builder_count: int = 0
    building_by_me: bool = False


def _to_out(
    issue: Issue,
    source_urls: list[str] | None = None,
    builder_count: int = 0,
    building_by_me: bool = False,
) -> IssueOut:
    return IssueOut(
        id=issue.id,
        title=issue.title,
        pain_point=plain_summary(issue.pain_point, 500) if issue.pain_point else None,
        body=plain_summary(issue.body, 1200) if issue.body else None,
        status=issue.status,
        domain=issue.domain,
        tags=issue.tags or [],
        report_count=issue.report_count,
        is_anonymous=issue.is_anonymous,
        first_seen=issue.first_seen,
        last_seen=issue.last_seen,
        source_urls=source_urls or [],
        origin=issue.origin or "web",
        field=issue.field or [], course=issue.course, sdg=issue.sdg or [],
        difficulty=issue.difficulty, est_weeks=issue.est_weeks, est_budget_php=issue.est_budget_php,
        builder_count=builder_count,
        building_by_me=building_by_me,
    )


async def issue_builders_map(
    db: AsyncSession,
    ids: list[int],
    viewer_id=None,
) -> tuple[dict[int, int], set[int]]:
    if not ids:
        return {}, set()
    rows = await db.execute(text(
        "SELECT issue_id, count(*) FROM issue_builders WHERE issue_id = ANY(:ids) GROUP BY issue_id"
    ), {"ids": ids})
    counts = {row[0]: int(row[1]) for row in rows}
    mine: set[int] = set()
    if viewer_id is not None:
        mrows = await db.execute(text(
            "SELECT issue_id FROM issue_builders WHERE issue_id = ANY(:ids) AND user_id = :uid"
        ), {"ids": ids, "uid": viewer_id})
        mine = {row[0] for row in mrows}
    return counts, mine


async def issue_sources(db: AsyncSession, ids: list[int]) -> dict[int, list[str]]:
    if not ids:
        return {}
    rows = await db.execute(text(
        "SELECT issue_id, url FROM issue_sources WHERE issue_id = ANY(:ids) ORDER BY id"
    ), {"ids": ids})
    sources: dict[int, list[str]] = {}
    for issue_id, url in rows:
        if url not in sources.setdefault(issue_id, []):
            sources[issue_id].append(url)
    return sources


@router.get("", response_model=list[IssueOut])
async def list_issues(
    domain: str | None = None,
    status: str | None = None,
    q: str | None = None,
    field: str | None = None,
    course: str | None = None,
    sdg: int | None = Query(default=None, ge=1, le=17),
    difficulty: int | None = Query(default=None, ge=1, le=5),
    max_weeks: int | None = Query(default=None, ge=1, le=104),
    max_budget: int | None = Query(default=None, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    source: int | None = None,
    tag: str | None = None,
    sort: str = Query(default="relevant", pattern="^(relevant|recent)$"),
    user: User | None = Depends(optional_user),
    db: AsyncSession = Depends(get_db),
) -> list[IssueOut]:
    stmt = select(Issue).where(Issue.visibility == "public")
    if source == 0:
        stmt = stmt.where(Issue.author_id.is_not(None))
    elif source is not None:
        stmt = stmt.where(text("EXISTS (SELECT 1 FROM issue_sources s WHERE s.issue_id = issues.id AND s.source_id = :source)").bindparams(source=source))
    if tag:
        stmt = stmt.where(
            text("EXISTS (SELECT 1 FROM unnest(issues.tags) t WHERE lower(t) = lower(:tag))")
            .bindparams(tag=tag.strip())
        )
    if domain:
        stmt = stmt.where(Issue.domain == domain)
    if status:
        stmt = stmt.where(Issue.status == status)
    if field:
        stmt = stmt.where(Issue.field.any(field))
    if course:
        stmt = stmt.where(Issue.course.ilike(course))
    if sdg:
        stmt = stmt.where(Issue.sdg.any(sdg))
    if difficulty:
        stmt = stmt.where(Issue.difficulty <= difficulty)
    if max_weeks:
        stmt = stmt.where(Issue.est_weeks <= max_weeks)
    if max_budget is not None:
        stmt = stmt.where(Issue.est_budget_php <= max_budget)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Issue.title.ilike(pattern), Issue.pain_point.ilike(pattern), Issue.body.ilike(pattern)))
    stmt = stmt.order_by(*([text("issues.audience_score DESC"), Issue.report_count.desc()] if sort == "relevant" else []),
                         Issue.last_seen.desc().nulls_last(), Issue.id.desc()).offset(offset).limit(limit)

    result = await db.execute(stmt)
    issues = result.scalars().all()
    ids = [row.id for row in issues]
    sources = await issue_sources(db, ids)
    counts, mine = await issue_builders_map(db, ids, user.id if user else None)
    return [_to_out(row, sources.get(row.id), counts.get(row.id, 0), row.id in mine) for row in issues]


@router.get("/{issue_id}", response_model=IssueOut)
async def get_issue(issue_id: int, user: User | None = Depends(optional_user),
                    db: AsyncSession = Depends(get_db)) -> IssueOut:
    allowed = Issue.visibility.in_(["public", "unlisted"])
    if user:
        allowed = or_(allowed, Issue.author_id == user.id)
    result = await db.execute(
        select(Issue).where(Issue.id == issue_id, allowed)
    )
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    sources = await issue_sources(db, [issue.id])
    counts, mine = await issue_builders_map(db, [issue.id], user.id if user else None)
    return _to_out(issue, sources.get(issue.id), counts.get(issue.id, 0), issue.id in mine)


class IssueAudience(BaseModel):
    visibility: str = Field(pattern="^(public|unlisted|private)$")


@router.patch("/{issue_id}/visibility")
async def change_issue_visibility(issue_id: int, body: IssueAudience, user: User = Depends(current_user),
                                  db: AsyncSession = Depends(get_db)):
    found = await db.scalar(update(Issue).where(Issue.id == issue_id, Issue.author_id == user.id)
                            .values(visibility=body.visibility).returning(Issue.id))
    if not found:
        raise HTTPException(404, "Issue not found")
    await db.commit()
    return {"ok": True}


@router.post("", response_model=IssueOut, status_code=201)
async def create_issue(
    body: IssueCreateIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> IssueOut:
    is_day_one = user.role != "admin" and is_new_account(user.created_at)
    await enforce_limit("issue_create", str(user.id), 3 if is_day_one else 10, 3600)
    combined = f"{body.title} {body.pain_point or ''} {body.body or ''}"
    if is_day_one and contains_link(combined):
        raise HTTPException(status_code=403, detail="New accounts under 24 hours cannot post links yet")
    if body.is_anonymous:
        if user.created_at > datetime.now(UTC) - timedelta(days=7):
            raise HTTPException(status_code=403, detail="Anonymous posting requires a seven-day-old account")
        await enforce_limit("anonymous_issue", str(user.id), 2, 86400)
    combined = f"{body.title} {body.pain_point or ''} {body.body or ''}"
    if contains_profanity(combined):
        raise HTTPException(status_code=400, detail="Content blocked by moderation filter")

    content_hash = hashlib.sha256(body.title.strip().lower().encode("utf-8")).hexdigest()
    existing = await db.scalar(select(Issue.id).where(Issue.content_hash == content_hash))
    if existing:
        raise HTTPException(status_code=409, detail="An issue with this title already exists")
    now = datetime.now(UTC)
    issue = Issue(
        origin="student",
        field=body.field, course=body.course, sdg=[n for n in body.sdg if 1 <= n <= 17],
        difficulty=body.difficulty, est_weeks=body.est_weeks, est_budget_php=body.est_budget_php,
        title=body.title.strip(),
        pain_point=body.pain_point,
        body=body.body,
        domain=body.domain,
        tags=body.tags,
        is_anonymous=body.is_anonymous,
        author_id=user.id,
        visibility=body.visibility,
        report_count=1,
        first_seen=now,
        last_seen=now,
        content_hash=content_hash,
    )
    db.add(issue)
    await db.flush()
    if body.source_url:
        await db.execute(text("""
            INSERT INTO issue_sources (issue_id, url) VALUES (:id, :url)
        """), {"id": issue.id, "url": str(body.source_url)})
    await db.commit()
    await db.refresh(issue)
    return _to_out(issue, [str(body.source_url)] if body.source_url else [])


@router.post("/{issue_id}/me-too", response_model=IssueOut)
async def me_too(
    issue_id: int,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> IssueOut:
    result = await db.execute(
        select(Issue).where(Issue.id == issue_id, Issue.visibility == "public")
    )
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    reaction = await db.execute(text("""
        INSERT INTO issue_reactions (issue_id, user_id) VALUES (:id, :uid)
        ON CONFLICT DO NOTHING RETURNING issue_id
    """), {"id": issue_id, "uid": user.id})
    if reaction.scalar_one_or_none() is not None:
        await db.execute(update(Issue).where(Issue.id == issue_id).values(
            report_count=Issue.report_count + 1, last_seen=datetime.now(UTC)
        ))
    await db.commit()
    await db.refresh(issue)
    sources = await issue_sources(db, [issue.id])
    counts, mine = await issue_builders_map(db, [issue.id], user.id)
    return _to_out(issue, sources.get(issue.id), counts.get(issue.id, 0), issue.id in mine)


@router.post("/{issue_id}/building", response_model=IssueOut)
async def toggle_building(
    issue_id: int,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> IssueOut:
    issue = await db.scalar(select(Issue).where(Issue.id == issue_id, Issue.visibility == "public"))
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    deleted = await db.scalar(text(
        "DELETE FROM issue_builders WHERE issue_id = :id AND user_id = :uid RETURNING issue_id"
    ), {"id": issue_id, "uid": user.id})
    if deleted is None:
        await db.execute(text(
            "INSERT INTO issue_builders (issue_id, user_id) VALUES (:id, :uid) ON CONFLICT DO NOTHING"
        ), {"id": issue_id, "uid": user.id})
    await db.commit()
    sources = await issue_sources(db, [issue.id])
    counts, mine = await issue_builders_map(db, [issue.id], user.id)
    return _to_out(issue, sources.get(issue.id), counts.get(issue.id, 0), issue.id in mine)
