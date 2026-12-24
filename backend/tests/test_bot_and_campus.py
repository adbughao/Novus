from pathlib import Path

from app.bots.digest import BOT_FOOTER, build_digest_post
from app.crawler.adapters.campus_repository import CampusRepositoryAdapter


def test_digest_bot_safety_gates() -> None:
    urls = ["https://example.com/1", "https://example.com/2"]

    # Paused bot never posts
    assert build_digest_post("Campus Wi-Fi drops", 5, urls, paused=True) is None
    # Daily cap reached
    assert build_digest_post("Campus Wi-Fi drops", 5, urls, posted_today=5, daily_cap=5) is None
    # Fewer than 2 sources blocked
    assert build_digest_post("Campus Wi-Fi drops", 5, [urls[0]]) is None
    # Profanity blocked
    assert build_digest_post("This is spam", 5, urls) is None

    post = build_digest_post("Campus Wi-Fi drops", 12, urls)
    assert post is not None
    assert "[BOT]" in post
    assert BOT_FOOTER in post


async def test_campus_repository_csv_adapter() -> None:
    sample_csv = Path(__file__).resolve().parents[1] / "seed" / "campus_sample.csv"
    adapter = CampusRepositoryAdapter(sample_csv)
    items = await adapter.fetch()

    assert len(items) == 20
    assert items[0].kind == "paper"
    assert items[0].extra["origin"] == "campus"
    assert any(item.extra["access_level"] == "restricted" for item in items)
