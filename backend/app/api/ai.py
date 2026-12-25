from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from app.llm.factory import custom_providers, make_provider
from app.api.auth import current_user
from app.models.core import User
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/ai", tags=["ai"])


class AITestIn(BaseModel):
    provider: str = "none"
    base_url: str | None = None
    model: str | None = None


@router.get("/providers")
async def list_custom_providers() -> list[str]:
    return sorted(custom_providers())


@router.post("/test")
async def test_ai_connection(
    body: AITestIn,
    x_ai_key: str | None = Header(default=None, alias="X-AI-Key"),
    user: User = Depends(current_user),
) -> dict[str, bool]:
    await enforce_limit("ai_test", str(user.id), 5, 300)
    try:
        provider = make_provider(body.provider, body.model, x_ai_key)
        return {"ok": await provider.test()}
    except Exception:
        return {"ok": False}
