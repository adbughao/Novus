from datetime import UTC, datetime, timedelta

from app.matching.match import classify_solution_kind, cosine_similarity


def test_cosine_similarity() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0
    assert cosine_similarity([], []) == 0.0


def test_classify_solution_kind_rules() -> None:
    assert classify_solution_kind("New Paper", is_preprint=True) == "experimental"
    assert classify_solution_kind("Python 3.12 LTS", summary="production ready") == "stable"

    old_date = datetime.now(UTC) - timedelta(days=900)
    assert classify_solution_kind("Mature Tool", published_at=old_date) == "stable"

    new_date = datetime.now(UTC) - timedelta(days=10)
    assert classify_solution_kind("Brand New Idea", published_at=new_date) == "experimental"
