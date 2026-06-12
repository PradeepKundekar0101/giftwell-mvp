import pytest

from app.api.recommendations import get_recommendation_service
from app.db.models import Product
from app.main import app
from app.services.recommendation import RecommendationService
from app.services.sources.base import Candidate


class FakeProvider:
    name = "catalog"

    def __init__(self, candidates):
        self._candidates = candidates

    async def get_candidates(self, filters, db):
        return self._candidates


class FakeCurator:
    def __init__(self, picks):
        self._picks = picks

    async def curate(self, filters, candidates, count):
        from app.services.ai.schema import Curation
        return [Curation(candidate_id=c, reason=r, rank=i + 1)
                for i, (c, r) in enumerate(self._picks)]


@pytest.fixture
def override_service():
    async def _install(candidates, picks):
        service = RecommendationService(
            providers={"catalog": FakeProvider(candidates)},
            curator=FakeCurator(picks),
        )
        app.dependency_overrides[get_recommendation_service] = lambda: service
    yield _install
    app.dependency_overrides.pop(get_recommendation_service, None)


async def test_recommendations_anonymous(client, db_session, override_service):
    p = Product(name="Mug", price_cents=2000, product_url="p1", source="catalog")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    cand = Candidate(candidate_id=p.id, product_id=p.id, name="Mug", description="",
                     price_cents=2000, currency="USD", category="", occasion_tags=[],
                     recipient_tags=[], vibe_tags=[], image_url=None, product_url="p1",
                     retailer=None, source="catalog")
    await override_service([cand], [(p.id, "great")])

    resp = await client.post("/recommendations", json={
        "recipient_details": "loves coffee", "occasion": "birthday",
        "relationship_type": "friend", "budget_min_cents": 1000,
        "budget_max_cents": 5000, "vibes": ["cozy"], "count": 2,
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["recommendations"][0]["reason"] == "great"
    assert body["search_id"]


async def test_recommendations_validation_error(client):
    resp = await client.post("/recommendations", json={
        "recipient_details": "x", "occasion": "birthday",
        "relationship_type": "friend", "budget_min_cents": 5000,
        "budget_max_cents": 1000,  # max < min
    })
    assert resp.status_code == 422
