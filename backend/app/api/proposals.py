from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.matching.proposals import (
    ProposalConstraints,
    ProposalResult,
    build_template_proposal,
)
from app.models.core import Proposal, User
from app.llm.factory import make_provider
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/proposals", tags=["proposals"])


class GenerateProposalIn(BaseModel):
    issue_title: str
    constraints: ProposalConstraints
    ai_model: str | None = None
    ai_provider: str = "none"
    result: ProposalResult | None = None


@router.post("/generate", response_model=ProposalResult)
async def generate_proposal(
    body: GenerateProposalIn,
    request: Request,
    x_ai_key: str | None = Header(default=None, alias="X-AI-Key"),
    db: AsyncSession = Depends(get_db),
) -> ProposalResult:
    if body.ai_provider != "none" and body.ai_model:
        user = await current_user(request, db)
        await enforce_limit("ai", str(user.id), 10, 300)
        try:
            provider = make_provider(body.ai_provider, body.ai_model, x_ai_key)
            prompt = (
                "Create a feasible student project proposal. Return only JSON matching this schema: "
                + str(ProposalResult.model_json_schema())
                + "\nIssue and constraints: " + body.model_dump_json(exclude={"result"})
            )
            result = ProposalResult.model_validate_json(await provider.complete(prompt))
            result.generated_by = "user_ai"
            return result
        except Exception:
            # Provider errors and invalid JSON fall back without exposing the key.
            pass
    return build_template_proposal(body.issue_title, body.constraints)


@router.post("", status_code=201)
async def save_proposal(
    body: GenerateProposalIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    result = body.result or build_template_proposal(body.issue_title, body.constraints)
    proposal = Proposal(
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
            SELECT id, issue_id, title, summary, domain, difficulty, est_weeks,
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
