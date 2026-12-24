import csv
from datetime import datetime
from pathlib import Path

from app.crawler.base import RawItem, SourceAdapter


class CampusRepositoryAdapter(SourceAdapter):
    """Config-only adapter for campus theses/papers (file/CSV mode for MVP)."""

    name = "campus_repository"
    kind = "paper"

    def __init__(self, csv_path: str | Path) -> None:
        self.csv_path = Path(csv_path)

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        _ = since
        if not self.csv_path.exists():
            return []

        items: list[RawItem] = []
        with self.csv_path.open("r", encoding="utf-8") as fh:
            for idx, row in enumerate(csv.DictReader(fh), start=1):
                title = (row.get("title") or "").strip()
                link = (row.get("link") or "").strip()
                if not title or not link:
                    continue
                authors = [a.strip() for a in (row.get("authors") or "").split(";") if a.strip()]
                keywords = [k.strip() for k in (row.get("keywords") or "").split(";") if k.strip()]
                items.append(
                    RawItem(
                        external_id=f"campus-{idx}",
                        kind="paper",
                        title=title,
                        body=(row.get("abstract") or "").strip() or None,
                        url=link,
                        authors=authors,
                        tags=keywords,
                        extra={
                            "origin": "campus",
                            "department": (row.get("department") or "").strip() or None,
                            "year": int(row["year"]) if (row.get("year") or "").isdigit() else None,
                            "access_level": (row.get("access_level") or "campus_only").strip(),
                        },
                    )
                )
        return items
