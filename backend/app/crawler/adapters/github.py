from datetime import datetime

import httpx

from app.crawler.base import RawItem, SourceAdapter


class GitHubIssuesAdapter(SourceAdapter):
    """GitHub issues adapter supporting label search or specific repos."""

    name = "github"
    kind = "issue"
    rate_limit_per_min = 10

    def __init__(
        self,
        *,
        labels: list[str] | None = None,
        repos: list[str] | None = None,
        token: str | None = None,
        user_agent: str = "Novus/0.1",
        source_name: str = "github",
        mode: str = "issues",
    ) -> None:
        self.labels = labels or []
        self.repos = repos or []
        self.token = token
        self.user_agent = user_agent
        self.name = source_name
        self.mode = mode
        self.kind = "release" if mode == "releases" else "issue"

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        _ = since
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/vnd.github+json",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        items: list[RawItem] = []
        async with httpx.AsyncClient(timeout=20.0, headers=headers) as client:
            if self.mode == "releases":
                for repo in self.repos[:3]:
                    resp = await client.get(
                        f"https://api.github.com/repos/{repo}/releases", params={"per_page": 10}
                    )
                    resp.raise_for_status()
                    for release in resp.json():
                        if release.get("draft") or not release.get("html_url"):
                            continue
                        date = release.get("published_at")
                        items.append(RawItem(
                            external_id=str(release["id"]), kind="release",
                            title=f"{repo} {release.get('name') or release.get('tag_name', '')}",
                            body=(release.get("body") or "")[:1000] or None,
                            url=release["html_url"],
                            published_at=datetime.fromisoformat(date.replace("Z", "+00:00")) if date else None,
                            tags=["github", repo],
                            extra={"score": (release.get("reactions") or {}).get("total_count", 0)},
                        ))
                return items
            if self.repos:
                for repo in self.repos[:3]:
                    resp = await client.get(
                        f"https://api.github.com/repos/{repo}/issues",
                        params={"state": "open", "per_page": 10},
                    )
                    resp.raise_for_status()
                    for issue in resp.json():
                        if "pull_request" in issue:
                            continue
                        items.append(self._parse_issue(issue))
            else:
                label_q = " ".join(f'label:"{lbl}"' for lbl in self.labels[:2])
                query = f"is:issue is:open {label_q}".strip()
                resp = await client.get(
                    "https://api.github.com/search/issues",
                    params={"q": query, "sort": "created", "per_page": 15},
                )
                resp.raise_for_status()
                for issue in resp.json().get("items", []):
                    items.append(self._parse_issue(issue))
        return items

    @staticmethod
    def _parse_issue(issue: dict) -> RawItem:
        created = issue.get("created_at")
        published = datetime.fromisoformat(created.replace("Z", "+00:00")) if created else None
        labels = [lbl.get("name", "") for lbl in issue.get("labels", []) if lbl.get("name")]
        body = (issue.get("body") or "")[:400] or None
        return RawItem(
            external_id=str(issue.get("id")),
            kind="issue",
            title=(issue.get("title") or "").strip(),
            body=body,
            url=issue.get("html_url", ""),
            published_at=published,
            authors=[issue["user"]["login"]] if issue.get("user", {}).get("login") else [],
            tags=labels,
            extra={"comments": issue.get("comments", 0),
                   "score": (issue.get("reactions") or {}).get("total_count", 0)},
        )
