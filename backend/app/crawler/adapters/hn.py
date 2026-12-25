from datetime import UTC, datetime

import httpx

from app.crawler.base import RawItem, SourceAdapter


class HackerNewsAdapter(SourceAdapter):
    name = "hacker_news"
    kind = "issue"
    rate_limit_per_min = 30

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        items: list[RawItem] = []
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get("https://hacker-news.firebaseio.com/v0/askstories.json")
            resp.raise_for_status()
            story_ids = resp.json()[:15]

            for sid in story_ids:
                item_resp = await client.get(
                    f"https://hacker-news.firebaseio.com/v0/item/{sid}.json"
                )
                if item_resp.status_code != 200:
                    continue
                data = item_resp.json() or {}
                title = data.get("title")
                if not title:
                    continue
                ts = data.get("time")
                published = datetime.fromtimestamp(ts, tz=UTC) if ts else None
                if since and published and published < since:
                    continue
                items.append(
                    RawItem(
                        external_id=str(sid),
                        kind="issue",
                        title=title,
                        body=data.get("text"),
                        url=data.get("url") or f"https://news.ycombinator.com/item?id={sid}",
                        published_at=published,
                        authors=[data["by"]] if data.get("by") else [],
                        tags=["hacker-news", "ask-hn"],
                    extra={"score": data.get("score", 0), "comments": data.get("descendants", 0)},
                    )
                )
        return items
