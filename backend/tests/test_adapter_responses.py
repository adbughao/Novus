"""Exercise adapters with local HTTP fixtures, without contacting external services."""
from datetime import UTC, datetime

import httpx
import pytest

from app.config import settings
from app.crawler.adapters.catalog import CrossrefAdapter, ForemAdapter, LemmyAdapter
from app.crawler.adapters.github import GitHubIssuesAdapter
from app.crawler.adapters.openalex import OpenAlexAdapter
from app.crawler.adapters.reddit import RedditAdapter
from app.crawler.adapters.rss import RSSAdapter
from app.crawler.adapters.store_reviews import StoreReviewsAdapter


@pytest.fixture
def mock_http(monkeypatch):
    original = httpx.AsyncClient
    def install(handler):
        monkeypatch.setattr(httpx, "AsyncClient",
            lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    return install


@pytest.mark.asyncio
async def test_rss_conditional_fetch(mock_http):
    def handler(request):
        if request.headers.get("if-none-match") == '"v1"':
            return httpx.Response(304)
        return httpx.Response(200, headers={"ETag": '"v1"'}, text="""
            <rss><channel><item><title>New sensor</title>
            <link>https://example.org/sensor</link><description>Release notes</description>
            </item></channel></rss>""")
    mock_http(handler)
    adapter = RSSAdapter("https://example.org/feed")
    assert (await adapter.fetch())[0].title == "New sensor"
    assert await adapter.fetch() == []


@pytest.mark.asyncio
async def test_catalog_adapters(mock_http):
    def handler(request):
        if "crossref" in request.url.host:
            return httpx.Response(200, json={"message": {"items": [
                {"title": ["Sensor networks"], "DOI": "10.123/test",
                 "published": {"date-parts": [[2024]]},
                 "author": [{"given": "A", "family": "Student"}]}]}})
        if "dev.to" in request.url.host:
            return httpx.Response(200, json=[{"id": 1, "title": "New tool",
                "url": "https://example.org/tool", "published_at": "2024-01-01T00:00:00Z"}])
        if "openalex" in request.url.host:
            return httpx.Response(200, json={"results": [{"id": "https://openalex.org/W1",
                "title": "Research", "publication_year": 2024,
                "authorships": [{"author": {"display_name": "A Student"}}],
                "open_access": {"is_oa": True}}]})
        return httpx.Response(200, json={"posts": [{"post": {"name": "Sensor fails",
            "ap_id": "https://example.org/post", "published": "2024-01-01T00:00:00Z"}}]})
    mock_http(handler)
    assert (await CrossrefAdapter("sensors").fetch())[0].authors == ["A Student"]
    assert (await ForemAdapter().fetch())[0].kind == "release"
    assert (await OpenAlexAdapter().fetch())[0].extra["open_access"]
    assert (await LemmyAdapter("https://example.org").fetch())[0].kind == "issue"


@pytest.mark.asyncio
async def test_github_release_and_issue(mock_http):
    def handler(request):
        if request.url.path.endswith("/releases"):
            return httpx.Response(200, json=[{"id": 1, "name": "v1",
                "html_url": "https://example.org/release", "published_at": "2024-01-01T00:00:00Z"}])
        return httpx.Response(200, json=[{"id": 2, "title": "Sensor fails",
            "html_url": "https://example.org/issue", "user": {"login": "student"}}])
    mock_http(handler)
    assert (await GitHubIssuesAdapter(mode="releases", repos=["a/b"]).fetch())[0].kind == "release"
    assert (await GitHubIssuesAdapter(repos=["a/b"]).fetch())[0].title == "Sensor fails"


@pytest.mark.asyncio
async def test_store_and_reddit_oauth_fixtures(mock_http, monkeypatch):
    monkeypatch.setattr(settings, "reddit_client_id", "test")
    monkeypatch.setattr(settings, "reddit_secret", "test")
    monkeypatch.setenv("TEST_STORE_TOKEN", "test")
    def handler(request):
        if request.url.path.endswith("/access_token"):
            return httpx.Response(200, json={"access_token": "test"})
        if "reddit" in request.url.host:
            return httpx.Response(200, json={"data": {"children": [{"data": {
                "id": "abc", "title": "Sensor fails", "permalink": "/r/test/comments/abc",
                "created_utc": 1704067200, "score": 2}}]}})
        if "apple" in request.url.host:
            return httpx.Response(200, json={"data": [{"id": "review", "attributes": {
                "rating": 2, "body": "Login fails", "createdDate": "2024-01-01T00:00:00Z"}}]})
        return httpx.Response(200, json={"reviews": [{"reviewId": "review", "comments": [
            {"userComment": {"text": "Login fails", "starRating": 2,
                             "lastModified": {"seconds": "1704067200"}}}]}]})
    mock_http(handler)
    assert (await RedditAdapter(["test"]).fetch())[0].title == "Sensor fails"
    for store, app in [("app_store", {"id": "123"}), ("google_play", {"package": "com.test.app"})]:
        adapter = StoreReviewsAdapter(store, {"token_env": "TEST_STORE_TOKEN",
            "apps": [{"name": "Wallet", "url": "https://example.org/app", **app}]})
        rows = await adapter.fetch(datetime(2023, 1, 1, tzinfo=UTC))
        assert rows[0].title == "Wallet: Login and authentication"
