from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class CandidateFilters:
    recipient_details: str
    occasion: str
    relationship_type: str
    budget_min_cents: int
    budget_max_cents: int
    vibes: list[str] = field(default_factory=list)
    limit: int = 30


@dataclass
class Candidate:
    candidate_id: str          # stable id used by the LLM to reference this item
    name: str
    description: str
    price_cents: int | None
    currency: str
    category: str
    occasion_tags: list[str]
    recipient_tags: list[str]
    vibe_tags: list[str]
    image_url: str | None
    product_url: str | None
    retailer: str | None
    source: str                # "catalog" | "web"
    product_id: str | None = None  # set when backed by a products row


class CandidateProvider(ABC):
    name: str

    @abstractmethod
    async def get_candidates(
        self, filters: CandidateFilters, db: AsyncSession
    ) -> list[Candidate]:
        ...
