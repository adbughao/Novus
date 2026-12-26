import re

import httpx
from pydantic import BaseModel, Field


class ProposalConstraints(BaseModel):
    skills: list[str]
    weeks: int = Field(default=8, ge=1, le=104)
    team_size: int = Field(default=2, ge=1, le=50)
    budget_php: int = Field(default=2000, ge=0)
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
    difficulty: int = Field(ge=1, le=5)
    fits_constraints: bool
    feasibility_score: float = Field(ge=0, le=1)
    generated_by: str
    ai_note: str | None = None
    related_sources: list[dict] = Field(default_factory=list)


def strip_json_fences(raw: str) -> str:
    """Strip optional ```json ... ``` markdown fences around model output."""
    text = raw.strip()
    match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?\s*```$", text, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else text


def safe_ai_error_reason(exc: Exception) -> str:
    """Map provider/validation errors to safe user-facing text with no keys or URLs."""
    if isinstance(exc, httpx.TimeoutException):
        return "AI request timed out; showing the template proposal instead."
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        if code in (401, 403):
            return f"AI provider rejected the API key or denied access (HTTP {code}); showing the template proposal instead."
        if code == 404:
            return "AI model or endpoint was not found (HTTP 404); check your model ID and try again."
        if code == 429:
            return "AI provider rate limit or quota was reached (HTTP 429); showing the template proposal instead."
        if code >= 500:
            return f"AI provider returned a server error (HTTP {code}); showing the template proposal instead."
        return f"AI provider returned HTTP {code}; showing the template proposal instead."
    if isinstance(exc, httpx.RequestError):
        return "Could not reach the AI provider; showing the template proposal instead."
    if isinstance(exc, ValueError):
        if "truncated" in str(exc).lower():
            return "AI response was cut off before finishing JSON; showing the template proposal instead."
        return "AI response did not match the required JSON format after retry; showing the template proposal instead."
    return "AI generation failed; showing the template proposal instead."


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


PROFILES = (
    (("3d print", "printing", "fixture", "filament"), "Print fixture evaluation",
     "Design one adjustable fixture, print a small test piece, and compare surface finish and material use against a baseline.",
     ["CAD", "Slicer", "3D printer"], "Printer access and material variation"),
    (("battery", "sensor", "arduino", "esp32", "iot"), "Sensor monitoring prototype",
     "Read one sensor, log measurements locally, and display threshold alerts on a simple dashboard.",
     ["Microcontroller", "Sensor", "Serial monitor"], "Sensor calibration and component availability"),
    (("login", "password", "ssh", "authentication", "security"), "Access management prototype",
     "Build a local test application with sign-in, access rules, and an audit view. Test valid and rejected access.",
     ["Python", "SQLite", "Test framework"], "Credential handling and access-control mistakes"),
    (("offline", "sync", "network", "wifi", "router"), "Connectivity monitor",
     "Capture connection state, queue one type of record while offline, and replay it when connectivity returns.",
     ["Python", "SQLite", "Network test tools"], "Duplicate records during reconnection"),
    (("search", "find", "discover", "recommend"), "Search and discovery tool",
     "Index a small dataset, provide keyword search and filters, and evaluate results against a set of example queries.",
     ["Python", "SQLite", "React"], "Poor search relevance on sparse data"),
    (("data", "report", "paper", "research", "analysis"), "Data analysis workspace",
     "Import one public dataset, validate records, and present a small set of charts with reproducible calculations.",
     ["Python", "pandas", "Chart library"], "Incomplete or biased input data"),
)


def build_template_proposal(issue_title: str, constraints: ProposalConstraints) -> ProposalResult:
    topic = " ".join(issue_title.split())[:200]
    profile = next((p for p in PROFILES if any(k in topic.lower() for k in p[0])), None)
    if profile:
        _, name, scope, tools, risk = profile
    else:
        name = "Problem tracking prototype"
        scope = (f"Interview intended users about {topic}, capture one repeatable example, "
                 "build a minimal workflow for it, and compare results with the current process.")
        tools = ["Interview notes", "Prototype toolkit", "Test checklist"]
        risk = "The problem may need further validation with users"
    if constraints.budget_php < 1000 and any(
        tool in {"3D printer", "Microcontroller"} for tool in tools
    ):
        scope = "Start with a simulation or borrowed equipment. " + scope
    if constraints.domain == "hardware" and not profile:
        scope = f"Prototype one physical component for {topic} using borrowed equipment or a simulator, then measure its performance."
    goal_note = {
        "portfolio": "Document the demo and design decisions for a portfolio.",
        "research": "Record a baseline and measurable evaluation results.",
        "capstone": "Prepare a reproducible evaluation and a final presentation.",
    }.get(constraints.goal, "Document the results and limitations.")
    required = 3
    known = {s.casefold().strip() for s in constraints.skills}
    covered = sum(tool.casefold() in known for tool in tools)
    score = compute_feasibility_score(
        skills_covered=covered,
        skills_required=required,
        weeks=constraints.weeks,
        budget_php=constraints.budget_php,
        team_size=constraints.team_size,
    )
    return ProposalResult(
        title=f"{name} · {topic[:60]}",
        summary=(
            f"A {constraints.domain} project addressing '{issue_title}' "
            f"scoped for {constraints.team_size} student(s) over {constraints.weeks} weeks. {goal_note}"
        ),
        why_original=f"Evaluate the proposed approach to '{topic}' against an existing workflow. Check similar projects before claiming novelty.",
        mvp_scope=scope,
        stretch=f"After validating the prototype, test a second scenario for {topic[:60]}.",
        parts_or_tools=tools,
        weekly_plan=make_weekly_plan(constraints.weeks, scope),
        risks=[risk, "Scope may exceed available time or budget"],
        difficulty=3 if constraints.weeks >= 4 else 4,
        fits_constraints=score >= 0.5,
        feasibility_score=score,
        generated_by="template",
    )


def make_weekly_plan(weeks: int, scope: str) -> list[str]:
    if weeks == 1:
        return ["Days 1–2: Define a baseline. Days 3–5: Build one small prototype. Days 6–7: Test and demo."]
    if weeks == 2:
        return ["Week 1: Define the baseline and build the smallest prototype.",
                "Week 2: Test against the baseline and present results."]
    design_end = max(1, weeks // 4)
    build_end = max(design_end + 1, weeks * 3 // 4)
    return [
        f"Weeks 1–{design_end}: Define users, requirements and a baseline.",
        f"Weeks {design_end + 1}–{build_end}: {scope}",
        f"Weeks {build_end + 1}–{weeks}: Test, compare results and prepare the demo.",
    ]
