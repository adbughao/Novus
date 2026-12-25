from app.crawler.adapters.store_reviews import review_item
from app.crawler.base import RawItem
from app.crawler.quality import accept_issue, can_cluster_titles
from app.api.push import valid_endpoint
from app.llm.factory import custom_providers, make_provider
from app.config import settings
from datetime import UTC, datetime


def test_issue_quality():
    def item(title, **extra):
        return RawItem(external_id="1", kind="issue", title=title, url="https://example.com", extra=extra)
    assert accept_issue(item("Sensor connection fails repeatedly", score=2, comments=0))
    assert not accept_issue(item("A guide to sensor design"))
    assert not accept_issue(item("Free money casino error"))
    assert not accept_issue(item("Sensor connection fails repeatedly", score=0, comments=0))
    assert can_cluster_titles("Sensor connection fails repeatedly", "Sensor connection fails on startup")
    assert not can_cluster_titles("Sensor connection fails", "Payment screen crashes")


def test_push_endpoints_and_providers():
    assert valid_endpoint("https://fcm.googleapis.com/fcm/send/abc")
    assert not valid_endpoint("https://fcm.googleapis.com.evil.example/path")
    assert not valid_endpoint("http://127.0.0.1/path")
    assert make_provider("openrouter", "vendor/model", "test").model == "vendor/model"
    assert make_provider("groq", "model", "test").base_url.startswith("https://api.groq.com/")


def test_configured_provider_allowlist(monkeypatch):
    monkeypatch.setattr(settings, "openai_compatible_providers", {
        "local_service": "https://ai.example.edu/v1", "unsafe": "http://127.0.0.1/v1",
        "bad/name": "https://example.edu/v1", "credentials": "https://user@example.edu/v1",
    })
    assert list(custom_providers()) == ["custom_local_service"]
    assert make_provider("custom_local_service", "model", "test").base_url == "https://ai.example.edu/v1"


def test_store_reviews_are_grouped_without_reviewer_identity():
    row = review_item("app_store", "Wallet", "review-id", 2, "Login keeps crashing",
                      datetime.now(UTC), "https://example.com/app")
    assert row.title == "Wallet: Login and authentication"
    assert row.authors == []
    assert review_item("app_store", "Wallet", "id", 5, "Great", datetime.now(UTC), "https://example.com") is None
