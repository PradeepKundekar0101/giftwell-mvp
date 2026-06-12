import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_optional_user
from app.core.rate_limit import limiter, recommend_rate_limit
from app.db.models import User
from app.db.session import get_db
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse
from app.services.ai.curator import GiftCurator
from app.services.recommendation import RecommendationService
from app.services.sources.catalog import CatalogSource
from app.services.sources.web import WebSource

router = APIRouter(tags=["recommendations"])


def get_recommendation_service() -> RecommendationService:
    return RecommendationService(
        providers={"catalog": CatalogSource(), "web": WebSource()},
        curator=GiftCurator(),
    )


@router.post("/recommendations", response_model=RecommendationResponse)
@limiter.limit(recommend_rate_limit)
async def recommend(
    request: Request,
    body: RecommendationRequest,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_optional_user),
    service: RecommendationService = Depends(get_recommendation_service),
):
    return await service.recommend(body, db, user)


@router.post("/recommendations/stream")
@limiter.limit(recommend_rate_limit)
async def recommend_stream(
    request: Request,
    body: RecommendationRequest,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_optional_user),
    service: RecommendationService = Depends(get_recommendation_service),
):
    async def event_source():
        try:
            async for event in service.recommend_stream(body, db, user):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:  # pragma: no cover - surfaced to client
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
