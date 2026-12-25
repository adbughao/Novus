from datetime import datetime

import httpx

from app.crawler.base import RawItem, SourceAdapter


class OpenAlexAdapter(SourceAdapter):
    """OpenAlex scholarly works adapter (polite metadata-only fetch)."""

    name = "openalex"
    kind = "paper"
    rate_limit_per_min = 20

    def __init__(self, user_agent: str = "Novus/0.1", contact_email: str | None = None) -> None:
        self.user_agent = user_agent
        self.contact_email = contact_email

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        params: dict = {"per-page": 15, "sort": "publication_date:desc"}
        if since:
            params["filter"] = f"from_publication_date:{since.date().isoformat()}"
        if self.contact_email:
            params["mailto"] = self.contact_email

        async with httpx.AsyncClient(
            timeout=20.0, headers={"User-Agent": self.user_agent}
        ) as client:
            resp = await client.get("https://api.openalex.org/works", params=params)
            resp.raise_for_status()
            data = resp.json()

        items: list[RawItem] = []
        for work in data.get("results", []):
            title = (work.get("title") or "").strip()
            wid = (work.get("id") or "").strip()
            if not title or not wid:
                continue
            authors = [
                a.get("author", {}).get("display_name", "")
                for a in work.get("authorships", [])
                if a.get("author", {}).get("display_name")
            ]
            items.append(
                RawItem(
                    external_id=wid.rsplit("/", 1)[-1],
                    kind="paper",
                    title=title,
                    body=None,
                    url=work.get("doi") or wid,
                    authors=authors,
                    tags=["openalex"],
                    extra={"year": work.get("publication_year"), "score": work.get("cited_by_count", 0),
                           "open_access": bool(work.get("open_access", {}).get("is_oa"))},
                )
            )
        return items
