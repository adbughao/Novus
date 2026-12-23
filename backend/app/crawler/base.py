from abc import ABC, abstractmethod
from datetime import datetime

from pydantic import BaseModel, Field


class RawItem(BaseModel):
    external_id: str
    kind: str  # issue | release | paper
    title: str
    body: str | None = None
    url: str
    published_at: datetime | None = None
    authors: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    extra: dict = Field(default_factory=dict)


class SourceAdapter(ABC):
    name: str
    kind: str
    rate_limit_per_min: int = 30

    @abstractmethod
    async def fetch(self, since: datetime | None) -> list[RawItem]: ...

    async def health(self) -> bool:
        return True
