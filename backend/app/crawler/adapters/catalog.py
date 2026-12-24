"""Public metadata adapters for Forem, Lemmy and Crossref."""
from datetime import UTC, datetime

import httpx

from app.crawler.base import RawItem, SourceAdapter
from app.crawler.text import plain_summary


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return date if date.tzinfo else date.replace(tzinfo=UTC)
    except ValueError:
        return None


class ForemAdapter(SourceAdapter):
    name = "forem"
    kind = "release"

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        async with httpx.AsyncClient(timeout=20, headers={
            "Accept": "application/vnd.forem.api-v1+json"
        }) as client:
            response = await client.get("https://dev.to/api/articles", params={"per_page": 15})
            response.raise_for_status()
        items = []
        for row in response.json():
            date = parse_date(row.get("published_at"))
            if not row.get("title") or not row.get("url") or (since and date and date < since):
                continue
            items.append(RawItem(external_id=str(row["id"]), kind=self.kind, title=row["title"],
                body=plain_summary(row.get("description")), url=row["url"], published_at=date,
                tags=["devto"]))
        return items


class LemmyAdapter(SourceAdapter):
    name = "lemmy"
    kind = "issue"

    def __init__(self, base_url: str, community: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.community = community

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        params = {"type_": "All", "sort": "New", "limit": 15}
        if self.community:
            params["community_name"] = self.community
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(f"{self.base_url}/api/v3/post/list", params=params)
            response.raise_for_status()
        items = []
        for view in response.json().get("posts", []):
            row = view.get("post", {})
            date = parse_date(row.get("published"))
            if not row.get("name") or not row.get("ap_id") or (since and date and date < since):
                continue
            items.append(RawItem(external_id=row["ap_id"], kind=self.kind, title=row["name"],
                body=row.get("body"), url=row["ap_id"], published_at=date, tags=["lemmy"]))
        return items


class CrossrefAdapter(SourceAdapter):
    name = "crossref"
    kind = "paper"

    def __init__(self, query: str, contact: str | None = None) -> None:
        self.query = query
        self.contact = contact

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        params = {"query": self.query, "rows": 15, "sort": "published", "order": "desc",
                  "filter": "type:journal-article"}
        if self.contact:
            params["mailto"] = self.contact
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get("https://api.crossref.org/works", params=params)
            response.raise_for_status()
        items = []
        for row in response.json().get("message", {}).get("items", []):
            titles, doi = row.get("title", []), row.get("DOI")
            if not titles or not doi:
                continue
            parts = row.get("published", {}).get("date-parts", [[]])[0]
            year = parts[0] if parts else None
            authors = [" ".join(filter(None, [a.get("given"), a.get("family")]))
                       for a in row.get("author", []) if a.get("family")]
            items.append(RawItem(external_id=doi, kind=self.kind, title=titles[0],
                url=f"https://doi.org/{doi}", authors=authors, tags=["crossref"],
                extra={"year": year}))
        return items
