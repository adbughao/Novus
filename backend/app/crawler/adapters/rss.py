from datetime import datetime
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

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(self.feed_url)
            resp.raise_for_status()

        root = ET.fromstring(resp.text)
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
        return items
