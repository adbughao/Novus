from pydantic import BaseModel


class ProposalConstraints(BaseModel):
    skills: list[str]
    weeks: int = 8
    team_size: int = 2
    budget_php: int = 2000
    goal: str = "portfolio"
    domain: str = "software"


class ProposalResult(BaseModel):
    title: str
    summary: str
    why_original: str
    mvp_scope: str
    stretch: str
    parts_or_tools: list[str]
    weekly_plan: list[str]
    risks: list[str]
    difficulty: int
    fits_constraints: bool
    feasibility_score: float
    generated_by: str


def compute_feasibility_score(
    skills_covered: int,
    skills_required: int,
    weeks: int,
    budget_php: int,
    team_size: int,
) -> float:
    skill_ratio = (skills_covered / skills_required) if skills_required > 0 else 1.0
    skill_ratio = min(max(skill_ratio, 0.0), 1.0)
    time_fit = min(weeks / 8.0, 1.0)
    budget_fit = min(budget_php / 2000.0, 1.0)
    team_fit = min(team_size / 3.0, 1.0)
    return round(skill_ratio * 0.4 + time_fit * 0.3 + budget_fit * 0.2 + team_fit * 0.1, 2)


def build_template_proposal(issue_title: str, constraints: ProposalConstraints) -> ProposalResult:
    score = compute_feasibility_score(
        skills_covered=len(constraints.skills),
        skills_required=max(len(constraints.skills), 3),
        weeks=constraints.weeks,
        budget_php=constraints.budget_php,
        team_size=constraints.team_size,
    )
    return ProposalResult(
        title=f"Forkpoint MVP: {issue_title[:60]}",
        summary=(
            f"A {constraints.domain} project addressing '{issue_title}' "
            f"scoped for {constraints.team_size} student(s) over {constraints.weeks} weeks."
        ),
        why_original="Targets a verified real-world issue with explicit Stable/Experimental trade-offs.",
        mvp_scope="Core problem workflow, data ingestion/storage, and a working demo UI.",
        stretch="Automated evaluation, mobile PWA polish, and Campus Repository integration.",
        parts_or_tools=constraints.skills or ["Python", "React", "PostgreSQL"],
        weekly_plan=[
            "Weeks 1-2: Requirements, architecture, and data model",
            "Weeks 3-5: Core implementation and integration",
            "Weeks 6-8: Testing, evaluation with classmates, and demo",
        ],
        risks=["Scope creep", "External API rate limits"],
        difficulty=3,
        fits_constraints=score >= 0.5,
        feasibility_score=score,
        generated_by="template",
    )
