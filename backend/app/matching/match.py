"""Score-based matching and rule-based Stable/Experimental classification (zero-cost fallback)."""

from datetime import UTC, datetime

ADOPTION_WORDS = {"lts", "stable", "production", "widely used", "standard", "v2", "v3", "v4"}


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def classify_solution_kind(
    title: str,
    summary: str | None = None,
    published_at: datetime | None = None,
    is_preprint: bool = False,
) -> str:
    """Rule-based fallback when no BYOK AI is connected (Part 13.2)."""
    if is_preprint:
        return "experimental"

    text = f"{title} {summary or ''}".lower()
    if any(word in text for word in ADOPTION_WORDS):
        return "stable"

    if published_at is not None:
        ref = published_at if published_at.tzinfo else published_at.replace(tzinfo=UTC)
        age_days = (datetime.now(UTC) - ref).days
        if age_days >= 730:
            return "stable"

    return "experimental"
