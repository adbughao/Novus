"""Import authorized, manually collected review data from CSV."""
import csv
import hashlib
from datetime import UTC, datetime
from pathlib import Path

from app.crawler.base import RawItem, SourceAdapter


class ReviewFileAdapter(SourceAdapter):
    kind = "issue"

    def __init__(self, path: str, store: str, max_stars: int = 3, limit: int = 200) -> None:
        self.path = Path(path)
        self.store = store
        self.name = store + "_reviews"
        self.max_stars = max_stars
        self.limit = min(max(limit, 1), 200)

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        items = []
        with self.path.open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):
                try:
                    rating = int(row.get("rating", ""))
                    date = datetime.fromisoformat(row.get("date", "").replace("Z", "+00:00"))
                except ValueError:
                    continue
                if date.tzinfo is None:
                    date = date.replace(tzinfo=UTC)
                topic = (row.get("topic") or "").strip()[:150]
                app = (row.get("app_name") or "").strip()[:100]
                url = (row.get("url") or "").strip()
                excerpt = (row.get("excerpt") or "").strip()[:200]
                if not (1 <= rating <= self.max_stars and topic and app and
                        url.startswith(("https://", "http://")) and excerpt):
                    continue
                if since and date < since:
                    continue
                identifier = hashlib.sha256(f"{app}|{date.isoformat()}|{excerpt}".encode()).hexdigest()
                items.append(RawItem(external_id=identifier, kind="issue",
                    title=f"{app}: {topic}", body=None, url=url, published_at=date,
                    tags=["app-review", self.store], extra={"store": self.store, "app_name": app,
                    "rating": rating, "excerpt": excerpt}))
                if len(items) >= self.limit:
                    break
        return items
