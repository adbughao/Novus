"""Read-only Reddit integration for approved OAuth applications."""
from datetime import UTC, datetime
import re

import httpx

from app.config import settings
from app.crawler.base import RawItem, SourceAdapter


class RedditAdapter(SourceAdapter):
    name = "reddit"
    kind = "issue"

    def __init__(self, communities: list[str]) -> None:
        self.communities = [c for c in communities[:5] if re.fullmatch(r"[A-Za-z0-9_]{2,40}", c)]

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        if not settings.reddit_client_id or not settings.reddit_secret:
            raise ValueError("Approved Reddit OAuth credentials are required")
        headers = {"User-Agent": settings.reddit_user_agent}
        items = []
        async with httpx.AsyncClient(timeout=20, follow_redirects=False, headers=headers) as client:
            token = await client.post("https://www.reddit.com/api/v1/access_token",
                auth=(settings.reddit_client_id, settings.reddit_secret),
                data={"grant_type": "client_credentials"})
            token.raise_for_status()
            client.headers["Authorization"] = "Bearer " + token.json()["access_token"]
            for community in self.communities:
                response = await client.get(f"https://oauth.reddit.com/r/{community}/new",
                                           params={"limit": 25, "raw_json": 1})
                response.raise_for_status()
                for child in response.json().get("data", {}).get("children", []):
                    row = child.get("data", {})
                    permalink = row.get("permalink", "")
                    if not permalink.startswith("/r/") or not row.get("title"):
                        continue
                    date = datetime.fromtimestamp(row["created_utc"], UTC)
                    if since and date < since:
                        continue
                    items.append(RawItem(external_id=row["id"], kind="issue", title=row["title"],
                        body=row.get("selftext"), url="https://www.reddit.com" + permalink,
                        published_at=date, tags=["reddit", community],
                        extra={"score": row.get("score", 0), "comments": row.get("num_comments", 0)}))
        return items
