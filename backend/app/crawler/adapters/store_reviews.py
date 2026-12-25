"""Authorized developer-account review APIs. Credentials stay in the worker."""
from datetime import UTC, datetime
import hashlib
import os
import re

import httpx

from app.crawler.base import RawItem, SourceAdapter
from app.crawler.text import plain_summary

TOPICS = (
    (r"login|log in|sign.in|password|otp|authentication", "Login and authentication"),
    (r"crash|freeze|frozen|hang", "Crashes and freezing"),
    (r"battery|power drain", "Battery usage"),
    (r"network|offline|connection|internet", "Connectivity"),
    (r"payment|transaction|refund|charge", "Payments"),
    (r"slow|lag|performance", "Performance"),
)


def review_item(store: str, app: str, identifier: str, rating: int, body: str,
                date: datetime, url: str) -> RawItem | None:
    if not 1 <= rating <= 3 or not body or not url.startswith("https://"):
        return None
    topic = next((label for pattern, label in TOPICS if re.search(pattern, body, re.I)), "Other feedback")
    # Group by app and topic without retaining reviewer identifiers.
    external = hashlib.sha256(f"{app}|{identifier}".encode()).hexdigest()
    return RawItem(external_id=external, kind="issue", title=f"{app}: {topic}", url=url,
        published_at=date, tags=["app-review", store], extra={
            "store": store, "app_name": app, "rating": rating,
            "excerpt": plain_summary(body, 160) or "",
        })


class StoreReviewsAdapter(SourceAdapter):
    kind = "issue"

    def __init__(self, store: str, config: dict) -> None:
        self.store = store
        self.config = config
        self.name = f"{store}_reviews"

    async def fetch(self, since: datetime | None = None) -> list[RawItem]:
        token = os.getenv(self.config.get("token_env", ""), "")
        if not token:
            raise ValueError("Authorized store access token is not configured")
        items = []
        async with httpx.AsyncClient(timeout=25, follow_redirects=False,
                                     headers={"Authorization": f"Bearer {token}"}) as client:
            for app in self.config.get("apps", [])[:20]:
                name = app["name"]
                if self.store == "app_store":
                    app_id = str(app["id"])
                    if not app_id.isdecimal():
                        raise ValueError("Invalid App Store app ID")
                    params = {"limit": 200, "fields[customerReviews]": "rating,title,body,createdDate"}
                    country = self.config.get("country")
                    if country:
                        params["filter[territory]"] = country.upper()
                    response = await client.get(
                        f"https://api.appstoreconnect.apple.com/v1/apps/{app_id}/customerReviews",
                        params=params)
                    response.raise_for_status()
                    for row in response.json().get("data", [])[:200]:
                        attr = row.get("attributes", {})
                        try:
                            date = datetime.fromisoformat(attr["createdDate"].replace("Z", "+00:00"))
                            item = review_item(self.store, name, row["id"], int(attr["rating"]),
                                attr.get("body", ""), date, app.get("url", ""))
                        except (KeyError, ValueError, TypeError):
                            continue
                        if item and (not since or date >= since):
                            items.append(item)
                else:
                    package = str(app["package"])
                    if not re.fullmatch(r"[A-Za-z0-9_.]+", package):
                        raise ValueError("Invalid Google Play package")
                    response = await client.get(
                        f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{package}/reviews",
                        params={"maxResults": 100})
                    response.raise_for_status()
                    for row in response.json().get("reviews", [])[:200]:
                        comment = next((c["userComment"] for c in row.get("comments", [])
                                        if "userComment" in c), {})
                        try:
                            date = datetime.fromtimestamp(int(comment["lastModified"]["seconds"]), UTC)
                            item = review_item(self.store, name, row["reviewId"], int(comment["starRating"]),
                                comment.get("text", ""), date, app.get("url", ""))
                        except (KeyError, ValueError, TypeError, OverflowError):
                            continue
                        if item and (not since or date >= since):
                            items.append(item)
        return items
