"""Compare a proposed title with public repositories and visible proposals."""
import re

import httpx
from sqlalchemy import text

from app.config import settings

STOP = {"the", "and", "for", "with", "from", "using", "based", "system", "project"}


def title_similarity(left: str, right: str) -> float:
    def words(value: str) -> set[str]:
        return {w for w in re.findall(r"[a-z0-9]+", value.lower()) if len(w) > 2 and w not in STOP}
    a, b = words(left), words(right)
    return len(a & b) / len(a | b) if a and b else 0.0


async def compare_titles(db, title: str, user_id) -> dict:
    rows = (await db.execute(text("""
        SELECT id, title FROM proposals
        WHERE user_id = :uid OR visibility = 'public'
        ORDER BY id DESC LIMIT 1000
    """), {"uid": user_id})).mappings().all()
    candidates = [
        {"name": r["title"], "url": None, "source": "Novus",
         "similarity": title_similarity(title, r["title"])} for r in rows
    ]
    github_available = False
    query = " ".join(re.findall(r"[A-Za-z0-9]+", title)[:8])
    if query:
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "Novus"}
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        try:
            async with httpx.AsyncClient(timeout=12, follow_redirects=False) as client:
                response = await client.get("https://api.github.com/search/repositories",
                                            params={"q": query, "per_page": 20}, headers=headers)
                response.raise_for_status()
                for repo in response.json().get("items", []):
                    candidates.append({"name": repo["full_name"], "url": repo["html_url"],
                        "source": "GitHub", "similarity": title_similarity(title, repo["name"])})
                github_available = True
        except (httpx.HTTPError, KeyError, ValueError):
            pass
    return {"projects": sorted((c for c in candidates if c["similarity"] > 0),
                               key=lambda c: c["similarity"], reverse=True)[:5],
            "github_available": github_available}
