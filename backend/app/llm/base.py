from abc import ABC, abstractmethod


class LLMProvider(ABC):
    name: str

    @abstractmethod
    async def complete(self, prompt: str, json_mode: bool = True) -> str: ...

    async def test(self) -> bool:
        return bool(await self.complete("Reply with the word ok", json_mode=False))
