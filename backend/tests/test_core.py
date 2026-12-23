import logging

from app.crawler.runner import compute_content_hash
from app.llm.providers.none import NoneProvider
from app.matching.proposals import (
    ProposalConstraints,
    build_template_proposal,
    compute_feasibility_score,
)
from app.moderation.filters import SecretMaskingFilter, contains_profanity


def test_content_hash_is_deterministic() -> None:
    h1 = compute_content_hash("Dorm Wi-Fi drops", "https://example.com/1")
    h2 = compute_content_hash("  dorm wi-fi drops ", "https://example.com/1")
    assert h1 == h2


def test_feasibility_score_bounds() -> None:
    score = compute_feasibility_score(
        skills_covered=3,
        skills_required=3,
        weeks=8,
        budget_php=2000,
        team_size=3,
    )
    assert score == 1.0


def test_template_proposal_fallback() -> None:
    result = build_template_proposal(
        "Slow campus enrollment queue",
        ProposalConstraints(skills=["Python", "React"], weeks=6, team_size=2, budget_php=1000),
    )
    assert result.generated_by == "template"
    assert 0.0 <= result.feasibility_score <= 1.0


async def test_none_provider() -> None:
    provider = NoneProvider()
    assert await provider.test() is True
    assert await provider.complete("hello") == ""


def test_profanity_and_secret_masking() -> None:
    assert contains_profanity("This is spam") is True
    assert contains_profanity("Clean technical issue") is False

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="",
        lineno=0,
        msg="Header X-AI-Key: sk-secret1234567890",
        args=(),
        exc_info=None,
    )
    SecretMaskingFilter().filter(record)
    assert "sk-secret1234567890" not in str(record.msg)
