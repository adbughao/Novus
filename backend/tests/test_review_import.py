from app.crawler.adapters.reviews import ReviewFileAdapter
from app.crawler.adapters.catalog import parse_date


async def test_review_import_excludes_names_and_high_ratings(tmp_path):
    path = tmp_path / "reviews.csv"
    path.write_text(
        "app_name,topic,url,rating,date,excerpt,reviewer\n"
        "Wallet,Login fails,https://example.com/app,2,2025-01-01,Login fails,Private Name\n"
        "Wallet,Works,https://example.com/app,5,2025-01-02,Works,Another Name\n",
        encoding="utf-8",
    )
    items = await ReviewFileAdapter(str(path), "app_store").fetch()
    assert len(items) == 1
    assert items[0].authors == []
    assert "Private Name" not in items[0].model_dump_json()
    assert items[0].extra["rating"] == 2


def test_catalog_dates():
    assert parse_date("2025-01-01T12:00:00Z").tzinfo is not None
    assert parse_date("invalid") is None
