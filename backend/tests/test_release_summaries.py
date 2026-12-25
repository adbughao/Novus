from app.crawler.text import plain_summary
from app.matching.proposals import ProposalConstraints, build_template_proposal


def test_summary_removes_markup_and_hidden_content():
    assert plain_summary('<div><img src="x"></div><p>Useful &amp; clear.</p><script>bad()</script>') == "Useful & clear."
    assert plain_summary('<p><a href="x">Comments</a></p>') == "Comments"


def test_proposals_vary_with_topic_and_duration():
    short = build_template_proposal("Battery sensor monitoring", ProposalConstraints(skills=[], weeks=2))
    long = build_template_proposal("Search public documents", ProposalConstraints(skills=[], weeks=8))
    assert short.mvp_scope != long.mvp_scope
    assert short.weekly_plan != long.weekly_plan
    assert len(short.weekly_plan) == 2
