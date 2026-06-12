import pytest

from app.services.sources.base import CandidateFilters
from app.services.sources.firecrawl_client import FirecrawlClient, _clean_title
from app.services.sources.web import WebSource


def test_clean_title_strips_retailer_and_keyword_stuffing():
    long = ("Custom Sourdough Bread Kitchen Towel, Personalized Baker Gift, "
            "Funny Sourdough Starter Towel, Bread Baking Gift for Mom - Etsy")
    assert _clean_title(long) == "Custom Sourdough Bread Kitchen Towel"
    assert _clean_title("Oxford Motorcycle Cleaner - eBay") == "Oxford Motorcycle Cleaner"
    assert _clean_title("Short Name") == "Short Name"
    assert _clean_title(None) is None


def test_allowlist_filters_to_ecommerce_domains():
    client = FirecrawlClient()
    client._domains = ["amazon.com", "ebay.com", "ikea.com"]
    assert client._in_allowlist("https://www.amazon.com/dp/B0XYZ") is True
    assert client._in_allowlist("https://ebay.com/itm/123") is True
    assert client._in_allowlist("https://www.nytimes.com/wirecutter/x") is False
    assert client._in_allowlist("https://reddit.com/r/gifts") is False
    assert client._in_allowlist("https://notamazon.com/x") is False  # no substring match


def test_is_product_url_keeps_listings_drops_search_pages():
    client = FirecrawlClient()
    # Real product listings
    assert client._is_product_url("https://www.etsy.com/listing/123/cool-mug") is True
    assert client._is_product_url("https://www.ebay.com/itm/287003959737") is True
    assert client._is_product_url("https://www.amazon.com/Foo/dp/B00B2BMUMW") is True
    assert client._is_product_url("https://www.walmart.com/ip/Foo/123") is True
    # Search / category / market pages — not products
    assert client._is_product_url("https://www.etsy.com/market/motorcycle_gifts") is False
    assert client._is_product_url("https://www.amazon.com/s?k=gifts") is False
    assert client._is_product_url("https://www.amazon.com/gp/most-gifted/x") is False
    assert client._is_product_url("https://www.walmart.com/c/kp/motorcycle") is False


class FakeFirecrawl:
    def __init__(self, products):
        self._products = products

    async def search_products(self, query: str):
        return self._products


def _filters(**kw):
    base = dict(recipient_details="loves coffee", occasion="birthday",
                relationship_type="friend", budget_min_cents=1000,
                budget_max_cents=5000, vibes=["cozy"], limit=10)
    base.update(kw)
    return CandidateFilters(**base)


async def test_web_normalizes_and_budget_filters(db_session):
    fake = FakeFirecrawl([
        {"name": "Pour-Over Set", "description": "nice", "price_usd": 30.0,
         "image_url": "i", "product_url": "https://shop/p1", "retailer": "Shop"},
        {"name": "Espresso Machine", "price_usd": 900.0,
         "product_url": "https://shop/p2"},  # over budget -> dropped
        {"name": "No URL"},  # missing product_url -> dropped
    ])
    out = await WebSource(client=fake).get_candidates(_filters(), db_session)
    names = [c.name for c in out]
    assert names == ["Pour-Over Set"]
    assert out[0].source == "web"
    assert out[0].price_cents == 3000
    assert out[0].product_id is None
    assert out[0].candidate_id == "web:https://shop/p1"


async def test_web_source_errors_propagate(db_session):
    class Boom:
        async def search_products(self, q):
            raise RuntimeError("firecrawl down")
    # WebSource itself does not swallow; the recommendation service does (Task 14).
    with pytest.raises(RuntimeError):
        await WebSource(client=Boom()).get_candidates(_filters(), db_session)
