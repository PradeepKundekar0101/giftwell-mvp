from sqlalchemy.ext.asyncio import AsyncSession

from app.services.images import search_images_bulk
from app.services.sources.base import Candidate, CandidateFilters, CandidateProvider
from app.services.sources.filtering import select_candidates
from app.services.sources.firecrawl_client import FirecrawlClient


def _build_query(f: CandidateFilters) -> str:
    # Product-oriented phrasing: "<interests> gift" reliably returns shoppable
    # product pages on Amazon/Etsy/etc., whereas "gifts for a <relationship>
    # who..." pulls in listicle articles.
    vibes = " ".join(f.vibes)
    return f"{f.recipient_details} {vibes} gift".strip()


def _to_candidate(raw: dict) -> Candidate | None:
    url = raw.get("product_url")
    if not url:
        return None
    price = raw.get("price_usd")
    price_cents = int(round(price * 100)) if isinstance(price, (int, float)) else None
    return Candidate(
        candidate_id=f"web:{url}",
        product_id=None,
        name=raw.get("name", "").strip() or "Untitled gift",
        description=raw.get("description", "") or "",
        price_cents=price_cents,
        currency="USD",
        category="",
        occasion_tags=[],
        recipient_tags=[],
        vibe_tags=[],
        image_url=raw.get("image_url"),
        product_url=url,
        retailer=raw.get("retailer"),
        source="web",
    )


class WebSource(CandidateProvider):
    name = "web"

    def __init__(self, client=None):
        self._client = client or FirecrawlClient()

    async def get_candidates(
        self, filters: CandidateFilters, db: AsyncSession
    ) -> list[Candidate]:
        raw = await self._client.search_products(_build_query(filters))
        candidates = [c for c in (_to_candidate(r) for r in raw) if c is not None]
        selected = select_candidates(candidates, filters, min_results=1)
        await self._attach_images(selected, filters)
        return selected

    async def _attach_images(
        self, candidates: list[Candidate], filters: CandidateFilters
    ) -> None:
        if not candidates:
            return
        jobs = [
            ([c.name, filters.recipient_details, filters.occasion], c.name)
            for c in candidates
        ]
        images = await search_images_bulk(jobs)
        for c, img in zip(candidates, images):
            c.image_url = img
