from app.db.models import Product
from app.services.sources.base import CandidateFilters
from app.services.sources.catalog import CatalogSource


async def _seed(db):
    db.add_all([
        Product(name="Trail Mug", description="", price_cents=2000, category="drinkware",
                occasion_tags=["birthday"], recipient_tags=["friend"],
                vibe_tags=["outdoorsy"], product_url="u1", in_stock=True),
        Product(name="Fancy Pen", description="", price_cents=9000, category="office",
                occasion_tags=["birthday"], recipient_tags=["colleague"],
                vibe_tags=["formal"], product_url="u2", in_stock=True),
        Product(name="Out Of Stock", description="", price_cents=2000, category="x",
                occasion_tags=["birthday"], recipient_tags=["friend"],
                vibe_tags=["outdoorsy"], product_url="u3", in_stock=False),
    ])
    await db.commit()


def _filters(**kw):
    base = dict(recipient_details="loves the outdoors", occasion="birthday",
                relationship_type="friend", budget_min_cents=1000,
                budget_max_cents=5000, vibes=["outdoorsy"], limit=10)
    base.update(kw)
    return CandidateFilters(**base)


async def test_catalog_returns_in_stock_in_budget_scored(db_session):
    await _seed(db_session)
    out = await CatalogSource().get_candidates(_filters(), db_session)
    ids = [c.name for c in out]
    assert "Trail Mug" in ids
    assert "Out Of Stock" not in ids       # in_stock filter
    assert "Fancy Pen" not in ids          # over budget
    assert out[0].source == "catalog"
    assert out[0].product_id is not None
    assert out[0].candidate_id == out[0].product_id
