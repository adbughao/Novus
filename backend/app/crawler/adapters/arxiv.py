from datetime import datetime
import xml.etree.ElementTree as ET

import httpx

from app.crawler.base import RawItem, SourceAdapter


class ArxivAdapter(SourceAdapter):
    name = "arxiv"
    kind = "paper"
    rate_limit_per_min = 20

    def __init__(self, categories: list[str] | None = None):
        self.categories = categories or ["cs.SE", "cs.AI", "cs.CY"]

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        query = "+OR+".join(f"cat:{category}" for category in self.categories)
        url = (
            "https://export.arxiv.org/api/query"
            f"?search_query={query}"
            "&start=0&max_results=15&sortBy=submittedDate&sortOrder=descending"
        )
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()

        root = ET.fromstring(resp.text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        items: list[RawItem] = []

        for entry in root.findall("atom:entry", ns):
            entry_id = entry.findtext("atom:id", default="", namespaces=ns).strip()
            title = " ".join(entry.findtext("atom:title", default="", namespaces=ns).split())
            summary = " ".join(entry.findtext("atom:summary", default="", namespaces=ns).split())
            published_str = entry.findtext("atom:published", default="", namespaces=ns)
            published = (
                datetime.fromisoformat(published_str.replace("Z", "+00:00"))
                if published_str
                else None
            )
            authors = [
                a.findtext("atom:name", default="", namespaces=ns)
                for a in entry.findall("atom:author", ns)
            ]
            if title and entry_id:
                items.append(
                    RawItem(
                        external_id=entry_id.rsplit("/", 1)[-1],
                        kind="paper",
                        title=title,
                        body=summary,
                        url=entry_id,
                        published_at=published,
                        authors=[a for a in authors if a],
                        tags=["arxiv"],
                    )
                )
        return items
