import asyncio
from datetime import UTC, datetime, timedelta
import hashlib
import logging
from pathlib import Path
import random
import re

import yaml

from app.config import settings
from app.crawler.adapters.arxiv import ArxivAdapter
from app.crawler.adapters.campus_repository import CampusRepositoryAdapter
from app.crawler.adapters.catalog import CrossrefAdapter, ForemAdapter, LemmyAdapter
from app.crawler.adapters.discourse import DiscourseAdapter
from app.crawler.adapters.github import GitHubIssuesAdapter
from app.crawler.adapters.hn import HackerNewsAdapter
from app.crawler.adapters.openalex import OpenAlexAdapter
from app.crawler.adapters.rss import RSSAdapter
from app.crawler.adapters.reviews import ReviewFileAdapter
from app.crawler.adapters.reddit import RedditAdapter
from app.crawler.adapters.stackexchange import StackExchangeAdapter
from app.crawler.adapters.store_reviews import StoreReviewsAdapter
from app.crawler.base import RawItem, SourceAdapter
from app.crawler.issue_ingest import store_complaint
from app.crawler.quality import accept_issue, audience_score
from app.crawler.text import plain_summary

logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)?\d{3,4}[\s.-]?\d{4}\b")

MAX_CONSECUTIVE_FAILURES = 5
DISABLE_DURATION = timedelta(hours=24)


def strip_pii(text: str | None) -> str | None:
    """Strip emails and phone numbers from crawled text before storage."""
    if not text:
        return text
    cleaned = EMAIL_RE.sub("[email]", text)
    cleaned = PHONE_RE.sub("[phone]", cleaned)
    return cleaned


def compute_content_hash(title: str, url: str) -> str:
    payload = f"{title.strip().lower()}|{url.strip()}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def should_disable_source(consecutive_failures: int) -> bool:
    """Auto-disable a source for 24 hours after 5 consecutive failures."""
    return consecutive_failures >= MAX_CONSECUTIVE_FAILURES


class SourceState:
    def __init__(self) -> None:
        self.failures: int = 0
        self.disabled_until: datetime | None = None
        self.last_sync_at: datetime | None = None
        self.last_status: str = "never"

    def is_disabled(self, now: datetime | None = None) -> bool:
        ref = now or datetime.now(UTC)
        return self.disabled_until is not None and ref < self.disabled_until

    def record_success(self, now: datetime | None = None) -> None:
        self.failures = 0
        self.disabled_until = None
        self.last_sync_at = now or datetime.now(UTC)
        self.last_status = "ok"

    def record_failure(self, err: str, now: datetime | None = None) -> None:
        ref = now or datetime.now(UTC)
        self.failures += 1
        self.last_sync_at = ref
        self.last_status = f"error: {err[:120]}"
        if should_disable_source(self.failures):
            self.disabled_until = ref + DISABLE_DURATION


async def run_adapter_with_retry(
    adapter: SourceAdapter,
    max_attempts: int = 3,
    state: SourceState | None = None,
) -> list[RawItem]:
    if state and state.is_disabled():
        logger.info("Skipping disabled adapter %s until %s", adapter.name, state.disabled_until)
        return []

    last_err = ""
    for attempt in range(1, max_attempts + 1):
        try:
            raw_items = await adapter.fetch(since=None)
            # Strip PII from stored excerpts
            cleaned: list[RawItem] = []
            for item in raw_items:
                cleaned.append(item.model_copy(update={
                    "title": strip_pii(item.title) or "", "body": strip_pii(item.body),
                }))
            if state:
                state.record_success()
            return cleaned
        except Exception as exc:
            last_err = str(exc)
            wait_s = 2**attempt
            logger.warning(
                "Adapter %s failed (attempt %d/%d): %s",
                adapter.name,
                attempt,
                max_attempts,
                exc,
            )
            if attempt < max_attempts:
                await asyncio.sleep(wait_s)

    if state:
        state.record_failure(last_err)
    return []


def load_adapters_from_yaml(config_path: str | Path) -> list[tuple[SourceAdapter, int]]:
    path = Path(config_path)
    if not path.exists():
        return [(HackerNewsAdapter(), 15), (ArxivAdapter(), 1440)]

    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    defaults = data.get("defaults", {})
    ua = defaults.get("user_agent", "Novus/0.1")
    if settings.crawler_contact:
        ua = f"{ua} (contact: {settings.crawler_contact})"
    result: list[tuple[SourceAdapter, int]] = []

    for src in data.get("sources", []):
        if not src.get("enabled", True):
            continue
        previous_count = len(result)
        adapter_type = src.get("adapter")
        poll = int(src.get("poll_minutes", 60))
        if adapter_type == "hackernews":
            result.append((HackerNewsAdapter(), poll))
        elif adapter_type == "reddit" and settings.feature_reddit:
            result.append((RedditAdapter(src.get("communities", [])), max(poll, 60)))
        elif adapter_type == "arxiv":
            result.append((ArxivAdapter(src.get("categories")), poll))
        elif adapter_type == "openalex":
            result.append((OpenAlexAdapter(user_agent=ua), poll))
        elif adapter_type == "crossref":
            result.append((CrossrefAdapter(src.get("query", "software engineering"),
                                          src.get("contact")), poll))
        elif adapter_type == "forem":
            result.append((ForemAdapter(), poll))
        elif adapter_type == "lemmy" and src.get("base_url"):
            result.append((LemmyAdapter(src["base_url"], src.get("community")), poll))
        elif adapter_type == "rss" and src.get("url"):
            result.append((RSSAdapter(src["url"], feed_name=src.get("id", "rss")), poll))
        elif adapter_type == "stackexchange" and src.get("site"):
            result.append((StackExchangeAdapter(src["site"], user_agent=ua), poll))
        elif adapter_type == "discourse" and src.get("base_url"):
            result.append(
                (DiscourseAdapter(src["base_url"], source_name=src.get("id", "discourse"), user_agent=ua), poll)
            )
        elif adapter_type == "github":
            result.append(
                (
                    GitHubIssuesAdapter(
                        mode=src.get("mode", "issues"),
                        token=settings.github_token or None,
                        labels=src.get("labels"),
                        repos=src.get("repos"),
                        user_agent=ua,
                        source_name=src.get("id", "github"),
                    ),
                    poll,
                )
            )
        elif adapter_type == "campus_repository" and settings.feature_campus_tab:
            campus_path = path.with_name("campus_repository.yaml")
            if campus_path.exists():
                campus = yaml.safe_load(campus_path.read_text(encoding="utf-8")) or {}
                mode = campus.get("mode", "file")
                if campus.get("enabled") and mode in {"file", "rest", "oai_pmh"}:
                    result.append((CampusRepositoryAdapter(
                        campus.get("file", {}).get("path", "/app/seed/campus_sample.csv"),
                        mode=mode, config=campus,
                    ), poll))
        elif adapter_type in {"app_store_reviews", "google_play_reviews"}:
            store = "app_store" if adapter_type == "app_store_reviews" else "google_play"
            enabled = settings.feature_appstore if store == "app_store" else settings.feature_playstore
            if enabled and src.get("mode") == "api":
                result.append((StoreReviewsAdapter(store, src), max(poll, 1440)))
            elif enabled and src.get("path"):
                result.append((ReviewFileAdapter(src["path"], store), max(poll, 1440)))
        if len(result) > previous_count:
            adapter = result[-1][0]
            adapter.name = src.get("id", adapter.name)
            adapter.domain = src.get("domain", "software")
    return result


async def sync_once() -> dict[str, int]:
    config_path = Path(__file__).resolve().parents[3] / "config" / "sources.yaml"
    adapters = load_adapters_from_yaml(config_path)
    counts: dict[str, int] = {}
    for adapter, _poll in adapters:
        items = await run_adapter_with_retry(adapter)
        await store_items(items, getattr(adapter, "domain", "software"))
        counts[adapter.name] = len(items)
        logger.info("Synced %d items from %s", len(items), adapter.name)
    return counts


async def store_items(items: list[RawItem], domain: str = "software", source_id: int | None = None) -> None:
    """Persist fetched items idempotently. Source URLs are retained on issues."""
    from sqlalchemy import select, text
    from sqlalchemy.dialects.postgresql import insert
    from app.db import AsyncSessionLocal
    from app.models.core import Issue, Paper, Release

    vectors: dict[str, list[float]] = {}
    if settings.enable_local_embeddings:
        candidates = [i for i in items if i.kind == "issue" and not i.extra.get("store") and accept_issue(i)]
        if candidates:
            try:
                from app.matching.embed import embed_batch
                encoded = await asyncio.to_thread(embed_batch, [i.title for i in candidates])
                vectors = {i.external_id: v for i, v in zip(candidates, encoded, strict=True)}
            except Exception:
                logger.exception("Issue embeddings unavailable; using exact title matching")
    async with AsyncSessionLocal() as db:
        for item in items:
            digest = compute_content_hash(item.title, item.url)
            common = dict(title=item.title, content_hash=digest, tags=item.tags)
            if item.kind == "issue":
                if item.extra.get("store"):
                    # Group manually classified complaints by app and topic.
                    review_hash = hashlib.sha256(
                        f"{item.extra['store']}|{item.title.casefold()}".encode()
                    ).hexdigest()
                    stmt = insert(Issue).values(title=item.title, content_hash=review_hash, origin="app_review",
                        tags=item.tags, domain=domain, first_seen=item.published_at,
                        last_seen=item.published_at, report_count=0)
                    # Origin is set separately because older ORM schemas omit the column.
                    await db.execute(stmt.on_conflict_do_nothing(index_elements=["content_hash"]))
                    issue_id = await db.scalar(select(Issue.id).where(Issue.content_hash == review_hash))
                    await db.execute(text("UPDATE issues SET origin = 'app_review' WHERE id = :id"),
                                     {"id": issue_id})
                    inserted = await db.scalar(text("""
                        INSERT INTO issue_sources (issue_id, source_id, url, external_id,
                            store, app_name, rating, excerpt)
                        VALUES (:id, :sid, :url, :external, :store, :app, :rating, :excerpt)
                        ON CONFLICT (source_id, external_id) DO NOTHING RETURNING id
                    """), {"id": issue_id, "sid": source_id, "url": item.url,
                        "external": item.external_id, "store": item.extra["store"],
                        "app": item.extra["app_name"], "rating": item.extra["rating"],
                        "excerpt": (strip_pii(item.extra["excerpt"]) or "")[:200]})
                    if inserted:
                        await db.execute(text("""
                            UPDATE issues SET report_count = report_count + 1,
                              first_seen = LEAST(first_seen, :date), last_seen = GREATEST(last_seen, :date)
                            WHERE id = :id
                        """), {"id": issue_id, "date": item.published_at})
                    continue
                if accept_issue(item):
                    await store_complaint(db, item, domain, source_id, vectors.get(item.external_id))
                    if source_id is not None:
                        await db.execute(text("""UPDATE issues SET audience_score=GREATEST(audience_score,:score)
                          WHERE id IN (SELECT issue_id FROM issue_sources WHERE source_id=:sid AND external_id=:eid)"""),
                          {"score": audience_score(item.extra), "sid": source_id, "eid": item.external_id})
            elif item.kind == "release":
                stmt = insert(Release).values(**common, url=item.url, domain=domain, source_id=source_id,
                    changelog_summary=plain_summary(item.body), published_at=item.published_at)
                await db.execute(stmt.on_conflict_do_nothing(index_elements=["content_hash"]))
                await db.execute(text("""UPDATE releases SET audience_score=GREATEST(audience_score,:score)
                  WHERE content_hash=:hash"""), {"score": audience_score(item.extra), "hash": digest})
            elif item.kind == "paper":
                origin = item.extra.get("origin", "outside")
                if origin == "campus":
                    digest = hashlib.sha256(f"campus:{source_id}:{digest}".encode()).hexdigest()
                access = item.extra.get("access_level", "public" if origin == "outside" else "restricted")
                if access not in {"public", "campus_only", "restricted"}:
                    access = "restricted"
                stmt = insert(Paper).values(title=item.title, content_hash=digest, source_id=source_id,
                    url=item.url, origin=origin, authors=item.authors, keywords=item.tags,
                    institution_id=item.extra.get("institution_id"),
                    institution_name=item.extra.get("institution_name"),
                    department=item.extra.get("department"), access_level=access, source_access_level=access,
                    abstract=item.body,
                    year=item.published_at.year if item.published_at else item.extra.get("year"),
                    open_access=item.extra.get("open_access"))
                if origin == "campus":
                    from sqlalchemy import case
                    stmt = stmt.on_conflict_do_update(index_elements=["content_hash"], set_={
                        "access_level": case(
                            (Paper.source_access_level.is_distinct_from(access), access),
                            else_=Paper.access_level),
                        "source_access_level": access, "institution_id": item.extra.get("institution_id"),
                    })
                else:
                    stmt = stmt.on_conflict_do_nothing(index_elements=["content_hash"])
                await db.execute(stmt)
                await db.execute(text("""UPDATE papers SET audience_score=GREATEST(audience_score,:score)
                  WHERE content_hash=:hash"""), {"score": audience_score(item.extra), "hash": digest})
        await db.commit()


async def sync_adapter(adapter: SourceAdapter, state: SourceState) -> None:
    from sqlalchemy import text
    from app.db import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        source = (await db.execute(text("""
            SELECT id, enabled, config FROM sources WHERE name = :name ORDER BY id LIMIT 1
        """), {"name": adapter.name})).mappings().one_or_none()
    if not source or not source["enabled"]:
        return
    health = (source["config"] or {}).get("health", {})
    state.failures = int(health.get("failures", 0))
    until = health.get("disabled_until")
    state.disabled_until = datetime.fromisoformat(until) if until else None
    if state.is_disabled():
        return
    if state.disabled_until:
        state.failures = 0
        state.disabled_until = None
    items = await run_adapter_with_retry(adapter, state=state)
    if state.last_status == "ok":
        await store_items(items, getattr(adapter, "domain", "software"), source["id"])
    import json
    health = {"failures": state.failures,
              "disabled_until": state.disabled_until.isoformat() if state.disabled_until else None}
    async with AsyncSessionLocal() as db:
        await db.execute(text("""
            UPDATE sources SET last_sync_at = now(), last_status = :status,
              config = COALESCE(config, '{}'::jsonb) || CAST(:health AS jsonb) WHERE id = :id
        """), {"status": (f"cooldown until {health['disabled_until']}" if state.disabled_until
                         else state.last_status), "id": source["id"],
               "health": json.dumps({"health": health})})
        await db.commit()


async def register_sources(adapters: list[tuple[SourceAdapter, int]]) -> None:
    from sqlalchemy import text
    from app.db import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(72419004)")):
            return
        for adapter, _ in adapters:
            await db.execute(text("""
                INSERT INTO sources (kind, adapter, name)
                SELECT :kind, :adapter, :name
                WHERE NOT EXISTS (SELECT 1 FROM sources WHERE name = :name)
            """), {"kind": adapter.kind, "adapter": type(adapter).__name__, "name": adapter.name})
        await db.commit()


async def wait_for_migrations() -> None:
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from sqlalchemy import text
    from sqlalchemy.exc import SQLAlchemyError
    from app.db import AsyncSessionLocal

    head = ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()
    while True:
        try:
            async with AsyncSessionLocal() as db:
                revision = await db.scalar(text("SELECT version_num FROM alembic_version LIMIT 1"))
                if revision == head:
                    return
        except SQLAlchemyError:
            logger.info("Waiting for database migrations")
        await asyncio.sleep(5)


async def run_scheduler() -> None:
    """Run enabled sources on their configured poll_minutes with small random jitter."""
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from app.bots.scheduler import publish_digest
    from app.bots.recognition import refresh_recognition
    from app.bots.retention import purge_expired
    from app.matching.worker import update_semantic_matches
    from app.notifications.push import deliver_push

    await wait_for_migrations()

    config_path = Path(__file__).resolve().parents[3] / "config" / "sources.yaml"
    adapters = load_adapters_from_yaml(config_path)
    await register_sources(adapters)
    states: dict[str, SourceState] = {}
    scheduler = AsyncIOScheduler(job_defaults={"coalesce": True, "misfire_grace_time": 120})
    async def refresh_managed_sources():
        from sqlalchemy import text
        from app.db import AsyncSessionLocal
        from app.api.admin import public_https_url
        async with AsyncSessionLocal() as db:
            rows = (await db.execute(text("""SELECT name,kind,config FROM sources
              WHERE adapter='managed_rss' AND enabled"""))).mappings().all()
        for row in rows:
            job_id = "managed:" + row["name"]
            url = (row["config"] or {}).get("url", "")
            if scheduler.get_job(job_id) or not await asyncio.to_thread(public_https_url, url):
                continue
            adapter = RSSAdapter(url, feed_name=row["name"])
            adapter.kind = row["kind"]
            scheduler.add_job(sync_adapter, "interval", minutes=60, args=[adapter, SourceState()],
                              id=job_id, max_instances=1, next_run_time=datetime.now(UTC))

    scheduler.add_job(refresh_managed_sources, "interval", seconds=60, id="managed_sources",
                      next_run_time=datetime.now(UTC) + timedelta(seconds=2), max_instances=1)
    scheduler.add_job(deliver_push, "interval", seconds=60, id="push_delivery", max_instances=1)
    scheduler.add_job(purge_expired, "interval", hours=1, id="retention",
                      next_run_time=datetime.now(UTC) + timedelta(seconds=45))
    scheduler.add_job(refresh_recognition, "interval", minutes=15, id="recognition",
                      next_run_time=datetime.now(UTC) + timedelta(seconds=30), max_instances=1)
    scheduler.add_job(update_semantic_matches, "interval", minutes=15, id="semantic_matches",
                      next_run_time=datetime.now(UTC) + timedelta(minutes=1), max_instances=1)
    scheduler.add_job(publish_digest, "interval", hours=1, id="daily_digest",
                      next_run_time=datetime.now(UTC) + timedelta(minutes=2))

    for index, (adapter, poll_minutes) in enumerate(adapters):
        state = SourceState()
        states[adapter.name] = state
        jitter = random.randint(0, 60)
        scheduler.add_job(
            sync_adapter,
            "interval",
            minutes=poll_minutes,
            jitter=jitter,
            args=[adapter, state],
            next_run_time=datetime.now(UTC) + timedelta(seconds=index * 3),
            id=adapter.name,
        )

    scheduler.start()
    logger.info("Worker scheduler started with %d sources", len(adapters))
    try:
        while True:
            await asyncio.sleep(60)
    except (KeyboardInterrupt, asyncio.CancelledError):
        scheduler.shutdown()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_scheduler())
