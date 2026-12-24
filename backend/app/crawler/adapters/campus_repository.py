import csv
import os
from datetime import datetime
from pathlib import Path
import xml.etree.ElementTree as ET

import httpx

from app.crawler.base import RawItem, SourceAdapter


class CampusRepositoryAdapter(SourceAdapter):
    """Config-only adapter for campus theses/papers (file/CSV mode for MVP)."""

    name = "campus_repository"
    kind = "paper"

    def __init__(self, csv_path: str | Path, *, mode: str = "file", config: dict | None = None) -> None:
        self.csv_path = Path(csv_path)
        self.mode = mode
        self.config = config or {}

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        _ = since
        if self.mode in {"oai_pmh", "rest"}:
            return await self.fetch_remote()
        if not self.csv_path.exists():
            return []

        items: list[RawItem] = []
        with self.csv_path.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                title = (row.get("title") or "").strip()
                link = (row.get("link") or "").strip()
                if not title or not link:
                    continue
                authors = [a.strip() for a in (row.get("authors") or "").split(";") if a.strip()]
                keywords = [k.strip() for k in (row.get("keywords") or "").split(";") if k.strip()]
                items.append(
                    RawItem(
                        external_id=link,
                        kind="paper",
                        title=title,
                        body=(row.get("abstract") or "").strip() or None,
                        url=link,
                        authors=authors,
                        tags=keywords,
                        extra={
                            "origin": "campus",
                            "institution_id": self.config.get("institution_id"),
                            "institution_name": self.config.get("institution_name", "Sample repository"),
                            "department": (row.get("department") or "").strip() or None,
                            "year": int(row["year"]) if (row.get("year") or "").isdigit() else None,
                            "access_level": (row.get("access_level") or "campus_only").strip(),
                        },
                    )
                )
        return items

    async def fetch_remote(self) -> list[RawItem]:
        items: list[RawItem] = []
        cfg = self.config
        async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
            if self.mode == "oai_pmh":
                spec = cfg["oai_pmh"]
                params = {"verb": "ListRecords", "metadataPrefix": spec.get("metadata_prefix", "oai_dc")}
                if spec.get("set"):
                    params["set"] = spec["set"]
                ns = {"o": "http://www.openarchives.org/OAI/2.0/",
                      "dc": "http://purl.org/dc/elements/1.1/"}
                for _ in range(10):
                    response = await client.get(spec["endpoint"], params=params)
                    response.raise_for_status()
                    root = ET.fromstring(response.content)
                    error = root.find("o:error", ns)
                    if error is not None:
                        if error.get("code") == "noRecordsMatch":
                            break
                        raise ValueError("Repository returned an OAI-PMH error")
                    for record in root.findall(".//o:record", ns):
                        if record.find("o:header", ns) is not None and record.find("o:header", ns).get("status") == "deleted":
                            continue
                        def values(key):
                            return [n.text.strip() for n in record.findall(f".//dc:{key}", ns) if n.text]
                        titles, links = values("title"), values("identifier")
                        link = next((v for v in links if v.startswith(("https://", "http://"))), "")
                        identifier = record.findtext("o:header/o:identifier", namespaces=ns)
                        if titles and link and identifier:
                            items.append(self.remote_item(identifier, titles[0], link, values("creator"),
                                " ".join(values("description")), values("subject"), " ".join(values("date"))))
                    token = root.findtext(".//o:resumptionToken", namespaces=ns)
                    if not token:
                        break
                    params = {"verb": "ListRecords", "resumptionToken": token}
            else:
                spec = cfg["rest"]
                token = os.getenv(spec.get("token_env", ""), "")
                headers = {"Authorization": f"Bearer {token}"} if token else {}
                response = await client.get(spec["base_url"], headers=headers)
                response.raise_for_status()
                rows = response.json()
                if isinstance(rows, dict):
                    rows = rows.get(spec.get("items_field", "items"), [])
                mapping = spec.get("field_map", {})
                for row in rows:
                    def field(key):
                        return row.get(mapping.get(key, key))
                    title, link = field("title"), field("link")
                    if not title or not isinstance(link, str) or not link.startswith(("https://", "http://")):
                        continue
                    authors = field("authors") or []
                    if isinstance(authors, str):
                        authors = [authors]
                    items.append(self.remote_item(str(row.get("id") or link), title, link, authors,
                        field("abstract") or "", [], str(field("year") or "")))
        return items

    def remote_item(self, identifier, title, link, authors, abstract, keywords, date) -> RawItem:
        year = next((int(part[:4]) for part in date.split() if part[:4].isdigit()), None)
        return RawItem(external_id=identifier, kind="paper", title=title, body=abstract or None,
            url=link, authors=authors, tags=keywords, extra={
                "origin": "campus", "institution_id": self.config.get("institution_id"),
                "institution_name": self.config.get("institution_name"),
                "access_level": self.config.get("default_access_level", "campus_only"),
                "year": year,
            })
