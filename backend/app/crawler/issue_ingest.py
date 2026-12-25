"""Deduplicate crawled complaints while retaining their source links."""
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.crawler.base import RawItem
from app.crawler.quality import can_cluster_titles
from app.crawler.text import plain_summary
from app.models.core import Issue


async def store_complaint(db: AsyncSession, item: RawItem, domain: str,
                          source_id: int | None, vector: list[float] | None = None) -> None:
    # Serialize matching and insertion across workers.
    await db.execute(text("SELECT pg_advisory_xact_lock(72419006)"))
    if source_id is not None:
        existing = await db.scalar(text("""
            SELECT issue_id FROM issue_sources WHERE source_id = :sid AND external_id = :eid
        """), {"sid": source_id, "eid": item.external_id})
        if existing:
            return
    base = select(Issue).where(Issue.origin == "web", Issue.author_id.is_(None),
                               Issue.domain == domain)
    issue = await db.scalar(base.where(func.lower(func.trim(Issue.title)) == item.title.strip().lower())
                            .limit(1))
    if issue is None and vector is not None:
        distance = Issue.embedding.cosine_distance(vector)
        candidates = (await db.execute(base.add_columns(distance.label("distance"))
            .where(Issue.embedding.is_not(None), distance <= 0.10).order_by(distance).limit(5))).all()
        issue = next((row for row, dist in candidates if can_cluster_titles(row.title, item.title)), None)
    if issue is None:
        import hashlib
        digest = hashlib.sha256(f"{item.title.strip().lower()}|{item.url.strip()}".encode()).hexdigest()
        stmt = insert(Issue).values(title=item.title, body=plain_summary(item.body, 500),
            origin="web", domain=domain, tags=item.tags, content_hash=digest,
            first_seen=item.published_at, last_seen=item.published_at, report_count=0,
            embedding=vector)
        await db.execute(stmt.on_conflict_do_nothing(index_elements=["content_hash"]))
        issue = await db.scalar(select(Issue).where(Issue.content_hash == digest))
    if issue is None:
        return
    same_url = await db.scalar(text("""
        SELECT 1 FROM issue_sources WHERE issue_id = :iid AND url = :url LIMIT 1
    """), {"iid": issue.id, "url": item.url})
    if same_url:
        return
    inserted = await db.scalar(text("""
        INSERT INTO issue_sources (issue_id, source_id, url, external_id)
        VALUES (:iid, :sid, :url, :eid)
        ON CONFLICT (source_id, external_id) DO NOTHING RETURNING id
    """), {"iid": issue.id, "sid": source_id, "url": item.url, "eid": item.external_id})
    if inserted:
        await db.execute(text("""
            UPDATE issues SET report_count = report_count + 1,
              first_seen = LEAST(first_seen, :date), last_seen = GREATEST(last_seen, :date)
            WHERE id = :iid
        """), {"iid": issue.id, "date": item.published_at})
