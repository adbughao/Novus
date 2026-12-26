from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.matching.proposals import (
    ProposalConstraints,
    ProposalResult,
    build_template_proposal,
    safe_ai_error_reason,
    strip_json_fences,
)
from app.models.core import Issue, Match, Paper, Proposal, Release, User
from app.llm.factory import make_provider
from app.matching.originality import compare_titles
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/proposals", tags=["proposals"])


@router.get("/public/{proposal_id}")
async def public_proposal(proposal_id: int, db: AsyncSession = Depends(get_db)):
    row = (await db.execute(text("""SELECT id,title,summary,plan FROM proposals
      WHERE id=:id AND visibility='public'"""), {"id": proposal_id})).mappings().first()
    if not row:
        raise HTTPException(404, "Public proposal not found")
    return dict(row)


class GenerateProposalIn(BaseModel):
    issue_title: str = Field(min_length=3, max_length=200)
    problem_description: str = Field(default="", max_length=4000)
    constraints: ProposalConstraints
    ai_model: str | None = None
    ai_provider: str = "none"
    result: ProposalResult | None = None
    issue_id: int | None = None


class OriginalityIn(BaseModel):
    title: str
    issue_id: int | None = None


@router.post("/originality")
async def check_originality(body: OriginalityIn, user: User = Depends(current_user),
                            db: AsyncSession = Depends(get_db)) -> dict:
    await enforce_limit("originality", str(user.id), 10, 300)
    if not 3 <= len(body.title.strip()) <= 200:
        raise HTTPException(status_code=422, detail="Title must be 3–200 characters")
    if body.issue_id is not None:
        issue = await db.get(Issue, body.issue_id)
        if not issue or issue.visibility != "public":
            raise HTTPException(status_code=404, detail="Issue not found")
        if body.title.strip() != issue.title:
            raise HTTPException(status_code=422, detail="Title must match the selected Issue")
    result = await compare_titles(db, body.title.strip(), user.id)
    if body.issue_id is not None and result["github_available"]:
        # Persist only public GitHub results for the Issue, never private proposal titles.
        await db.execute(text("SELECT pg_advisory_xact_lock(72419005, hashint8(CAST(:id AS bigint)))"),
                         {"id": body.issue_id})
        await db.execute(text("DELETE FROM similar_projects WHERE issue_id = :id"), {"id": body.issue_id})
        for project in result["projects"]:
            if project["source"] == "GitHub":
                await db.execute(text("""
                    INSERT INTO similar_projects (issue_id, name, url, similarity)
                    VALUES (:id, :name, :url, :similarity)
                """), {"id": body.issue_id, "name": project["name"], "url": project["url"],
                       "similarity": project["similarity"]})
        await db.commit()
    return result


@router.post("/generate", response_model=ProposalResult)
async def generate_proposal(
    body: GenerateProposalIn,
    request: Request,
    x_ai_key: str | None = Header(default=None, alias="X-AI-Key"),
    db: AsyncSession = Depends(get_db),
) -> ProposalResult:
    context = []
    issue_context = f"{body.issue_title}\n{body.problem_description}"
    if body.issue_id is not None:
        issue = await db.get(Issue, body.issue_id)
        if not issue or issue.visibility != "public":
            raise HTTPException(status_code=404, detail="Issue not found")
        issue_context = f"{issue.title}\n{issue.pain_point or ''}\n{issue.body or ''}"
        matches = (await db.scalars(select(Match).where(Match.issue_id == issue.id)
                                   .order_by(Match.score.desc()).limit(5))).all()
        for match in matches:
            model = {"release": Release, "paper": Paper}.get(match.target_type)
            target = await db.get(model, match.target_id) if model else None
            if target and (model is not Paper or target.access_level == "public"):
                context.append({"title": target.title, "url": target.url, "kind": match.kind})
        if not context:
            from app.api.matches import issue_matches
            for match in (await issue_matches(issue.id, db))[:5]:
                context.append({"title": match["title"], "url": match["url"], "kind": match["kind"]})
    else:
        from app.api.discovery import public_candidates
        from app.api.matches import relevance
        candidates = await public_candidates(db)
        ranked = sorted(((relevance(body.issue_title, f"{c['title']} {c['summary'] or ''}"), c)
                         for c in candidates if c["url"]), key=lambda x: x[0], reverse=True)
        context = [{"title": c["title"], "url": c["url"], "kind": c["kind"]}
                   for score, c in ranked[:5] if score >= .18]
    ai_note: str | None = None
    if body.ai_provider != "none":
        if not body.ai_model:
            ai_note = "No AI model ID was configured; showing the template proposal instead."
        elif body.ai_provider != "ollama" and not x_ai_key:
            ai_note = "No API key was provided for this session; showing the template proposal instead."
        else:
            user = await current_user(request, db)
            await enforce_limit("ai", str(user.id), 10, 300)
            try:
                provider = make_provider(body.ai_provider, body.ai_model, x_ai_key)
                prompt = (
                    "Create a feasible student project proposal. Return only JSON matching this schema: "
                    + str(ProposalResult.model_json_schema())
                    + "\nUse only these source links as evidence: " + str(context)
                    + "\nIssue context: " + issue_context[:4000]
                    + "\nIssue and constraints: " + body.model_dump_json(exclude={"result"})
                )
                for attempt in range(2):
                    try:
                        raw = strip_json_fences(await provider.complete(prompt))
                        result = ProposalResult.model_validate_json(raw)
                        result.generated_by = "user_ai"
                        result.ai_note = None
                        baseline = build_template_proposal(body.issue_title, body.constraints)
                        result.feasibility_score = baseline.feasibility_score
                        result.fits_constraints = baseline.fits_constraints
                        result.related_sources = context
                        return result
                    except ValueError as exc:
                        if "truncated" in str(exc).lower() or attempt:
                            raise
                        prompt += "\nThe previous response failed validation. Follow the schema exactly."
            except Exception as exc:
                # Never expose keys, headers, or raw provider URLs in responses or logs.
                ai_note = safe_ai_error_reason(exc)
    result = build_template_proposal(body.issue_title, body.constraints)
    result.ai_note = ai_note
    result.related_sources = context
    if body.problem_description:
        result.summary += f" Problem context: {body.problem_description[:500]}"
    if context:
        result.why_original += " Compare the prototype with the linked sources before claiming novelty."
    return result


@router.post("", status_code=201)
async def save_proposal(
    body: GenerateProposalIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    result = body.result or build_template_proposal(body.issue_title, body.constraints)
    if body.issue_id is not None:
        issue = await db.get(Issue, body.issue_id)
        if not issue or issue.visibility != "public":
            raise HTTPException(status_code=404, detail="Issue not found")
    proposal = Proposal(
        issue_id=body.issue_id,
        user_id=user.id,
        title=result.title,
        summary=result.summary,
        domain=body.constraints.domain,
        difficulty=result.difficulty,
        est_weeks=body.constraints.weeks,
        team_size=body.constraints.team_size,
        budget_php=body.constraints.budget_php,
        skills=body.constraints.skills,
        plan=result.model_dump(),
        feasibility_score=result.feasibility_score,
        generated_by=result.generated_by,
        visibility="private",
    )
    db.add(proposal)
    await db.commit()
    await db.refresh(proposal)
    return {"id": proposal.id}


@router.get("")
async def list_proposals(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    res = await db.execute(
        text(
            """
            SELECT id, issue_id, title, summary, domain, difficulty, est_weeks, visibility,
                   team_size, budget_php, feasibility_score, generated_by, created_at
            FROM proposals
            WHERE user_id = :uid
            ORDER BY created_at DESC
            LIMIT 50
            """
        ),
        {"uid": user.id},
    )
    return [dict(row) for row in res.mappings().all()]


class ProposalAudience(BaseModel):
    public: bool


@router.patch("/{proposal_id}/visibility")
async def proposal_visibility(proposal_id: int, body: ProposalAudience,
                              user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    found = await db.scalar(text("""UPDATE proposals SET visibility=:visibility
      WHERE id=:id AND user_id=:uid RETURNING id"""),
      {"visibility": "public" if body.public else "private", "id": proposal_id, "uid": user.id})
    if not found:
        raise HTTPException(404, "Proposal not found")
    await db.commit()
    return {"ok": True}


@router.post("/{proposal_id}/bookmark", status_code=201)
async def bookmark_proposal(
    proposal_id: int,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    exists = await db.execute(
        text("SELECT id FROM proposals WHERE id = :pid"),
        {"pid": proposal_id},
    )
    if not exists.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Proposal not found")
    await db.execute(
        text(
            """
            INSERT INTO proposal_bookmarks (proposal_id, user_id)
            VALUES (:pid, :uid)
            ON CONFLICT DO NOTHING
            """
        ),
        {"pid": proposal_id, "uid": user.id},
    )
    await db.commit()
    return {"ok": True}
