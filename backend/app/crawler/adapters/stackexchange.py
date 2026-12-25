from datetime import UTC, datetime

import httpx

from app.crawler.base import RawItem, SourceAdapter


class StackExchangeAdapter(SourceAdapter):
    """Generic Stack Exchange adapter (e.g. stackoverflow, electronics)."""

    name = "stackexchange"
    kind = "issue"
    rate_limit_per_min = 20

    def __init__(self, site: str, user_agent: str = "Novus/0.1") -> None:
        self.site = site
        self.name = f"stackexchange_{site}"
        self.user_agent = user_agent

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        params: dict = {
            "order": "desc",
            "sort": "creation",
            "site": self.site,
            "pagesize": 15,
        }
        if since:
            params["fromdate"] = int(since.timestamp())

        async with httpx.AsyncClient(
            timeout=20.0, headers={"User-Agent": self.user_agent}
        ) as client:
            resp = await client.get("https://api.stackexchange.com/2.3/questions", params=params)
            resp.raise_for_status()
            data = resp.json()

        items: list[RawItem] = []
        for q in data.get("items", []):
            title = (q.get("title") or "").strip()
            link = (q.get("link") or "").strip()
            if not title or not link:
                continue
            ts = q.get("creation_date")
            published = datetime.fromtimestamp(ts, UTC) if ts else None
            items.append(
                RawItem(
                    external_id=str(q.get("question_id")),
                    kind="issue",
                    title=title,
                    body=None,
                    url=link,
                    published_at=published,
                    authors=[q["owner"]["display_name"]] if q.get("owner", {}).get("display_name") else [],
                    tags=q.get("tags", []),
                    extra={"score": q.get("score", 0), "comments": q.get("answer_count", 0)},
                )
            )
        return items
