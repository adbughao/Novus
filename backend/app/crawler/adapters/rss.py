from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET

import httpx

from app.crawler.base import RawItem, SourceAdapter


class RSSAdapter(SourceAdapter):
    name = "rss"
    kind = "release"
    rate_limit_per_min = 20

    def __init__(self, feed_url: str, feed_name: str = "rss") -> None:
        self.feed_url = feed_url
        self.name = feed_name
        self.validators: dict[str, str] = {}

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        async with httpx.AsyncClient(timeout=15.0, headers={"User-Agent": "Novus/0.1"}) as client:
            resp = await client.get(self.feed_url, headers=self.validators)
            if resp.status_code == 304:
                return []
            resp.raise_for_status()

        root = ET.fromstring(resp.text)
        self.validators = {}
        if resp.headers.get("etag"):
            self.validators["If-None-Match"] = resp.headers["etag"]
        if resp.headers.get("last-modified"):
            self.validators["If-Modified-Since"] = resp.headers["last-modified"]
        items: list[RawItem] = []
        for elem in root.findall(".//item")[:20]:
            title = (elem.findtext("title") or "").strip()
            link = (elem.findtext("link") or "").strip()
            desc = (elem.findtext("description") or "").strip()
            pub_raw = elem.findtext("pubDate")
            published = parsedate_to_datetime(pub_raw) if pub_raw else None
            if since and published and published < since:
                continue
            if title and link:
                items.append(
                    RawItem(
                        external_id=link,
                        kind=self.kind,
                        title=title,
                        body=desc or None,
                        url=link,
                        published_at=published,
                        tags=[self.name],
                    )
                )
        if not items:
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for entry in root.findall("a:entry", ns)[:20]:
                title = (entry.findtext("a:title", default="", namespaces=ns) or "").strip()
                links = entry.findall("a:link", ns)
                link = next((a.get("href", "") for a in links if a.get("rel", "alternate") == "alternate"), "")
                body = entry.findtext("a:summary", default="", namespaces=ns)
                date = entry.findtext("a:published", default="", namespaces=ns) or entry.findtext(
                    "a:updated", default="", namespaces=ns
                )
                try:
                    published = datetime.fromisoformat(date.replace("Z", "+00:00")) if date else None
                except ValueError:
                    published = None
                if published and published.tzinfo is None:
                    published = published.replace(tzinfo=UTC)
                if since and published and published < since:
                    continue
                if title and link:
                    items.append(RawItem(external_id=link, kind=self.kind, title=title,
                        body=body or None, url=link, published_at=published, tags=[self.name]))
        return items
