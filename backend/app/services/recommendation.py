import asyncio
import logging
from collections.abc import AsyncIterator

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Product, Recommendation, Search, User
from app.schemas.product import ProductOut
from app.schemas.recommendation import (
    RecommendationItem,
    RecommendationRequest,
    RecommendationResponse,
)
from app.services.sources.base import Candidate, CandidateFilters

logger = logging.getLogger("giftwell.recommend")


class RecommendationService:
    def __init__(self, providers: dict, curator):
        self._providers = providers  # {"catalog": CatalogSource(), "web": WebSource()}
        self._curator = curator

    async def recommend(
        self, req: RecommendationRequest, db: AsyncSession, user: User | None
    ) -> RecommendationResponse:
        filters = CandidateFilters(
            recipient_details=req.recipient_details,
            occasion=req.occasion,
            relationship_type=req.relationship_type,
            budget_min_cents=req.budget_min_cents,
            budget_max_cents=req.budget_max_cents,
            vibes=req.vibes,
            limit=30,
        )
        candidates = await self._gather(req.sources, filters, db)
        by_id = {c.candidate_id: c for c in candidates}

        degraded = False
        if candidates:
            try:
                curations = await self._curator.curate(filters, candidates, req.count)
            except Exception as exc:  # AI-failure fallback
                logger.warning("curator failed, falling back: %s", exc)
                degraded = True
                curations = self._fallback(candidates, req.count)
            if not curations:
                degraded = True
                curations = self._fallback(candidates, req.count)
        else:
            curations = []

        ordered = [(by_id[c.candidate_id], c.reason, c.rank)
                   for c in curations if c.candidate_id in by_id]

        search = Search(user_id=user.id if user else None, input=req.model_dump())
        db.add(search)
        await db.flush()

        items: list[RecommendationItem] = []
        for candidate, reason, rank in ordered:
            product = await self._ensure_product(candidate, db)
            db.add(Recommendation(search_id=search.id, product_id=product.id,
                                  rank=rank, reason=reason))
            items.append(RecommendationItem(
                rank=rank, reason=reason, product=ProductOut.model_validate(product)
            ))

        await db.commit()
        return RecommendationResponse(
            search_id=search.id, request=req, recommendations=items, degraded=degraded
        )

    async def recommend_stream(
        self, req: RecommendationRequest, db: AsyncSession, user: User | None
    ) -> AsyncIterator[dict]:
        """Yield SSE-friendly events: stage updates, then items one-by-one, then done."""
        filters = CandidateFilters(
            recipient_details=req.recipient_details,
            occasion=req.occasion,
            relationship_type=req.relationship_type,
            budget_min_cents=req.budget_min_cents,
            budget_max_cents=req.budget_max_cents,
            vibes=req.vibes,
            limit=30,
        )

        yield {"type": "stage", "stage": "profile"}
        yield {"type": "stage", "stage": "catalog" if "catalog" in req.sources else "web"}
        if "web" in req.sources:
            yield {"type": "stage", "stage": "web"}

        candidates = await self._gather(req.sources, filters, db)
        by_id = {c.candidate_id: c for c in candidates}

        search = Search(user_id=user.id if user else None, input=req.model_dump())
        db.add(search)
        await db.flush()

        yield {"type": "stage", "stage": "curating", "candidates": len(candidates)}

        emitted = 0
        degraded = False
        if candidates:
            try:
                async for cur in self._curator.curate_stream(
                    filters, candidates, req.count
                ):
                    cand = by_id.get(cur.candidate_id)
                    if cand is None:
                        continue
                    product = await self._ensure_product(cand, db)
                    db.add(Recommendation(
                        search_id=search.id, product_id=product.id,
                        rank=cur.rank, reason=cur.reason,
                    ))
                    emitted += 1
                    yield {
                        "type": "item",
                        "item": RecommendationItem(
                            rank=cur.rank, reason=cur.reason,
                            product=ProductOut.model_validate(product),
                        ).model_dump(),
                    }
            except Exception as exc:  # streaming/AI failure
                logger.warning("stream curation failed: %s", exc)

            if emitted == 0:
                degraded = True
                for cur in self._fallback(candidates, req.count):
                    cand = by_id[cur.candidate_id]
                    product = await self._ensure_product(cand, db)
                    db.add(Recommendation(
                        search_id=search.id, product_id=product.id,
                        rank=cur.rank, reason=cur.reason,
                    ))
                    emitted += 1
                    yield {
                        "type": "item",
                        "item": RecommendationItem(
                            rank=cur.rank, reason=cur.reason,
                            product=ProductOut.model_validate(product),
                        ).model_dump(),
                    }

        await db.commit()
        yield {
            "type": "done",
            "search_id": search.id,
            "degraded": degraded,
            "count": emitted,
        }

    async def _gather(
        self, sources: list[str], filters: CandidateFilters, db: AsyncSession
    ) -> list[Candidate]:
        providers = [self._providers[s] for s in sources if s in self._providers]

        async def run(provider):
            try:
                return await provider.get_candidates(filters, db)
            except Exception as exc:  # source-failure fallback
                logger.warning("source %s failed: %s", provider.name, exc)
                return []

        results = await asyncio.gather(*[run(p) for p in providers])
        merged: dict[str, Candidate] = {}
        for group in results:
            for c in group:
                merged.setdefault(c.candidate_id, c)
        return list(merged.values())

    def _fallback(self, candidates: list[Candidate], count: int):
        from app.services.ai.schema import Curation

        top = candidates[:count]
        return [Curation(candidate_id=c.candidate_id,
                         reason="A thoughtful pick within your budget.", rank=i + 1)
                for i, c in enumerate(top)]

    async def _ensure_product(self, candidate: Candidate, db: AsyncSession) -> Product:
        if candidate.product_id:
            return (
                await db.execute(
                    select(Product).where(Product.id == candidate.product_id)
                )
            ).scalar_one()
        # Web candidate: upsert by product_url
        existing = (
            await db.execute(
                select(Product).where(Product.product_url == candidate.product_url)
            )
        ).scalar_one_or_none()
        if existing:
            return existing
        product = Product(
            name=candidate.name,
            description=candidate.description,
            price_cents=candidate.price_cents,
            currency=candidate.currency,
            category=candidate.category,
            occasion_tags=candidate.occasion_tags,
            recipient_tags=candidate.recipient_tags,
            vibe_tags=candidate.vibe_tags,
            image_url=candidate.image_url,
            product_url=candidate.product_url,
            retailer=candidate.retailer,
            source="web",
        )
        db.add(product)
        await db.flush()
        return product
