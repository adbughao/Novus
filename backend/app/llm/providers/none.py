from app.llm.base import LLMProvider


class NoneProvider(LLMProvider):
    name = "none"

    async def complete(self, prompt: str, json_mode: bool = True) -> str:
        return ""

    async def test(self) -> bool:
        return True
