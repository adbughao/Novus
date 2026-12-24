import asyncio
from datetime import UTC, datetime, timedelta
import hashlib
import logging
from pathlib import Path
import random
import re

import yaml

from app.crawler.adapters.arxiv import ArxivAdapter
from app.crawler.adapters.discourse import DiscourseAdapter
from app.crawler.adapters.github import GitHubIssuesAdapter
from app.crawler.adapters.hn import HackerNewsAdapter
from app.crawler.adapters.openalex import OpenAlexAdapter
from app.crawler.adapters.rss import RSSAdapter
from app.crawler.adapters.stackexchange import StackExchangeAdapter
from app.crawler.base import RawItem, SourceAdapter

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
                cleaned.append(item.model_copy(update={"body": strip_pii(item.body)}))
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
    result: list[tuple[SourceAdapter, int]] = []

    for src in data.get("sources", []):
        if not src.get("enabled", True):
            continue
        adapter_type = src.get("adapter")
        poll = int(src.get("poll_minutes", 60))
        if adapter_type == "hackernews":
            result.append((HackerNewsAdapter(), poll))
        elif adapter_type == "arxiv":
            result.append((ArxivAdapter(), poll))
        elif adapter_type == "openalex":
            result.append((OpenAlexAdapter(user_agent=ua), poll))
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
                        labels=src.get("labels"),
                        repos=src.get("repos"),
                        user_agent=ua,
                        source_name=src.get("id", "github"),
                    ),
                    poll,
                )
            )
    return result


async def sync_once() -> dict[str, int]:
    config_path = Path(__file__).resolve().parents[3] / "config" / "sources.yaml"
    adapters = load_adapters_from_yaml(config_path)
    counts: dict[str, int] = {}
    for adapter, _poll in adapters:
        items = await run_adapter_with_retry(adapter)
        counts[adapter.name] = len(items)
        logger.info("Synced %d items from %s", len(items), adapter.name)
    return counts


async def run_scheduler() -> None:
    """Run enabled sources on their configured poll_minutes with small random jitter."""
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    config_path = Path(__file__).resolve().parents[3] / "config" / "sources.yaml"
    adapters = load_adapters_from_yaml(config_path)
    states: dict[str, SourceState] = {}
    scheduler = AsyncIOScheduler()

    for adapter, poll_minutes in adapters:
        state = SourceState()
        states[adapter.name] = state
        jitter = random.randint(0, 60)
        scheduler.add_job(
            run_adapter_with_retry,
            "interval",
            minutes=poll_minutes,
            jitter=jitter,
            args=[adapter, 3, state],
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
    asyncio.run(sync_once())
