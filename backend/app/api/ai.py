from fastapi import APIRouter, Header
from pydantic import BaseModel

from app.llm.providers.none import NoneProvider
from app.llm.providers.openai_compatible import OpenAICompatibleProvider

router = APIRouter(prefix="/ai", tags=["ai"])


class AITestIn(BaseModel):
    provider: str = "none"
    base_url: str | None = None
    model: str | None = None


@router.post("/test")
async def test_ai_connection(
    body: AITestIn,
    x_ai_key: str | None = Header(default=None, alias="X-AI-Key"),
) -> dict[str, bool]:
    if body.provider == "none":
        return {"ok": await NoneProvider().test()}
    if body.provider == "openai_compatible":
        if not body.base_url or not body.model or not x_ai_key:
            return {"ok": False}
        try:
            provider = OpenAICompatibleProvider(body.base_url, body.model, x_ai_key)
            return {"ok": await provider.test()}
        except Exception:
            return {"ok": False}
    return {"ok": False}
