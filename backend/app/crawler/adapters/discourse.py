from datetime import datetime

import httpx

from app.crawler.base import RawItem, SourceAdapter


class DiscourseAdapter(SourceAdapter):
    """Generic Discourse forum adapter (reads /latest.json)."""

    name = "discourse"
    kind = "issue"
    rate_limit_per_min = 15

    def __init__(self, base_url: str, source_name: str = "discourse", user_agent: str = "Novus/0.1") -> None:
        self.base_url = base_url.rstrip("/")
        self.name = source_name
        self.user_agent = user_agent

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        async with httpx.AsyncClient(
            timeout=20.0, headers={"User-Agent": self.user_agent}
        ) as client:
            resp = await client.get(f"{self.base_url}/latest.json")
            resp.raise_for_status()
            data = resp.json()

        items: list[RawItem] = []
        for topic in data.get("topic_list", {}).get("topics", [])[:15]:
            title = (topic.get("title") or "").strip()
            tid = topic.get("id")
            if not title or not tid:
                continue
            created = topic.get("created_at")
            published = (
                datetime.fromisoformat(created.replace("Z", "+00:00")) if created else None
            )
            if since and published and published < since:
                continue
            slug = topic.get("slug") or "topic"
            items.append(
                RawItem(
                    external_id=str(tid),
                    kind="issue",
                    title=title,
                    body=topic.get("excerpt") or None,
                    url=f"{self.base_url}/t/{slug}/{tid}",
                    published_at=published,
                    tags=topic.get("tags", []),
                )
            )
        return items
