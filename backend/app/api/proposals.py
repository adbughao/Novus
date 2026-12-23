from fastapi import APIRouter, Header
from pydantic import BaseModel

from app.matching.proposals import (
    ProposalConstraints,
    ProposalResult,
    build_template_proposal,
)

router = APIRouter(prefix="/proposals", tags=["proposals"])


class GenerateProposalIn(BaseModel):
    issue_title: str
    constraints: ProposalConstraints


@router.post("/generate", response_model=ProposalResult)
async def generate_proposal(
    body: GenerateProposalIn,
    x_ai_key: str | None = Header(default=None, alias="X-AI-Key"),
) -> ProposalResult:
    # MVP: template fallback when no AI key is provided (zero-cost BYOK)
    _ = x_ai_key
    return build_template_proposal(body.issue_title, body.constraints)
