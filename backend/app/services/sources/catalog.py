from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Product
from app.services.sources.base import Candidate, CandidateFilters, CandidateProvider
from app.services.sources.filtering import select_candidates


def _to_candidate(p: Product) -> Candidate:
    return Candidate(
        candidate_id=p.id,
        product_id=p.id,
        name=p.name,
        description=p.description or "",
        price_cents=p.price_cents,
        currency=p.currency,
        category=p.category,
        occasion_tags=list(p.occasion_tags or []),
        recipient_tags=list(p.recipient_tags or []),
        vibe_tags=list(p.vibe_tags or []),
        image_url=p.image_url,
        product_url=p.product_url,
        retailer=p.retailer,
        source="catalog",
    )


class CatalogSource(CandidateProvider):
    name = "catalog"

    async def get_candidates(
        self, filters: CandidateFilters, db: AsyncSession
    ) -> list[Candidate]:
        rows = (
            await db.execute(select(Product).where(Product.in_stock.is_(True)))
        ).scalars().all()
        candidates = [_to_candidate(p) for p in rows]
        return select_candidates(candidates, filters)
