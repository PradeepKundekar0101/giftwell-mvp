from sqlalchemy import select

from app.db.models import Product, Search
from app.schemas.recommendation import RecommendationRequest
from app.services.recommendation import RecommendationService
from app.services.sources.base import Candidate


def _req(**kw):
    base = dict(recipient_details="loves coffee", occasion="birthday",
                relationship_type="friend", budget_min_cents=1000,
                budget_max_cents=5000, vibes=["cozy"], count=2, sources=["catalog"])
    base.update(kw)
    return RecommendationRequest(**base)


class FakeProvider:
    def __init__(self, name, candidates, fail=False):
        self.name = name
        self._candidates = candidates
        self._fail = fail

    async def get_candidates(self, filters, db):
        if self._fail:
            raise RuntimeError("provider down")
        return self._candidates


class FakeCurator:
    def __init__(self, picks):
        self._picks = picks  # list of (candidate_id, reason)

    async def curate(self, filters, candidates, count):
        from app.services.ai.schema import Curation
        return [Curation(candidate_id=c, reason=r, rank=i + 1)
                for i, (c, r) in enumerate(self._picks)]


async def _catalog_product(db) -> Product:
    p = Product(name="Mug", price_cents=2000, product_url="p1", source="catalog")
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return p


async def test_recommend_persists_and_returns(db_session):
    product = await _catalog_product(db_session)
    cand = Candidate(candidate_id=product.id, product_id=product.id, name="Mug",
                     description="", price_cents=2000, currency="USD", category="",
                     occasion_tags=[], recipient_tags=[], vibe_tags=[], image_url=None,
                     product_url="p1", retailer=None, source="catalog")
    service = RecommendationService(
        providers={"catalog": FakeProvider("catalog", [cand])},
        curator=FakeCurator([(product.id, "perfect for them")]),
    )
    resp = await service.recommend(_req(), db_session, user=None)
    assert resp.recommendations[0].product.id == product.id
    assert resp.recommendations[0].reason == "perfect for them"
    assert resp.degraded is False
    rows = (await db_session.execute(select(Search))).scalars().all()
    assert len(rows) == 1


async def test_web_candidate_is_upserted_to_products(db_session):
    web_cand = Candidate(candidate_id="web:https://shop/p9", product_id=None,
                         name="Web Gift", description="d", price_cents=3000,
                         currency="USD", category="", occasion_tags=[],
                         recipient_tags=[], vibe_tags=[], image_url="i",
                         product_url="https://shop/p9", retailer="Shop", source="web")
    service = RecommendationService(
        providers={"web": FakeProvider("web", [web_cand])},
        curator=FakeCurator([("web:https://shop/p9", "found online")]),
    )
    resp = await service.recommend(_req(sources=["web"]), db_session, user=None)
    item = resp.recommendations[0]
    assert item.product.source == "web"
    assert item.product.id  # got a real products row id
    saved = (await db_session.execute(
        select(Product).where(Product.product_url == "https://shop/p9")
    )).scalar_one()
    assert saved.name == "Web Gift"


async def test_provider_failure_degrades_not_crashes(db_session):
    service = RecommendationService(
        providers={"catalog": FakeProvider("catalog", [], fail=True)},
        curator=FakeCurator([]),
    )
    resp = await service.recommend(_req(), db_session, user=None)
    assert resp.recommendations == []  # no candidates, but no crash


async def test_curator_failure_falls_back_to_candidates(db_session):
    product = await _catalog_product(db_session)
    cand = Candidate(candidate_id=product.id, product_id=product.id, name="Mug",
                     description="", price_cents=2000, currency="USD", category="",
                     occasion_tags=[], recipient_tags=[], vibe_tags=[], image_url=None,
                     product_url="p1", retailer=None, source="catalog")

    class BoomCurator:
        async def curate(self, *a, **k):
            raise RuntimeError("openai down")

    service = RecommendationService(
        providers={"catalog": FakeProvider("catalog", [cand])},
        curator=BoomCurator(),
    )
    resp = await service.recommend(_req(), db_session, user=None)
    assert resp.degraded is True
    assert resp.recommendations[0].product.id == product.id
