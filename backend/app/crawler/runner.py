import asyncio
import hashlib
import logging

from app.crawler.adapters.arxiv import ArxivAdapter
from app.crawler.adapters.hn import HackerNewsAdapter
from app.crawler.base import RawItem, SourceAdapter

logger = logging.getLogger(__name__)


def compute_content_hash(title: str, url: str) -> str:
    payload = f"{title.strip().lower()}|{url.strip()}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


async def run_adapter_with_retry(adapter: SourceAdapter, max_attempts: int = 3) -> list[RawItem]:
    for attempt in range(1, max_attempts + 1):
        try:
            return await adapter.fetch(since=None)
        except Exception as exc:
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
    return []


async def sync_once() -> dict[str, int]:
    adapters: list[SourceAdapter] = [HackerNewsAdapter(), ArxivAdapter()]
    counts: dict[str, int] = {}
    for adapter in adapters:
        items = await run_adapter_with_retry(adapter)
        counts[adapter.name] = len(items)
        logger.info("Synced %d items from %s", len(items), adapter.name)
    return counts


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(sync_once())
