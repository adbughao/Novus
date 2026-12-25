from app.matching.originality import title_similarity
from app.crawler.adapters.reddit import RedditAdapter
from app.matching.proposals import ProposalConstraints, build_template_proposal


def test_title_similarity():
    assert title_similarity("Sensor battery monitor", "Battery sensor monitor") == 1
    assert title_similarity("Sensor battery", "Payment gateway") == 0
    assert title_similarity("", "") == 0


def test_reddit_community_validation():
    adapter = RedditAdapter(["learnprogramming", "../private", "bad/name"])
    assert adapter.communities == ["learnprogramming"]


def test_template_respects_short_schedule():
    result = build_template_proposal("Sensor battery monitor",
        ProposalConstraints(skills=["Python"], weeks=1, team_size=1, budget_php=0))
    assert len(result.weekly_plan) == 1
    assert 0 <= result.feasibility_score <= 1
