import asyncio
import logging

from app.config import get_settings

logger = logging.getLogger("giftwell.firecrawl")

# JSON schema describing one product extracted from a page.
PRODUCT_EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "products": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "price_usd": {"type": "number"},
                    "image_url": {"type": "string"},
                    "product_url": {"type": "string"},
                    "retailer": {"type": "string"},
                },
                "required": ["name", "product_url"],
            },
        }
    },
    "required": ["products"],
}


class FirecrawlClient:
    """Thin async wrapper over firecrawl-py search+extract.

    Returns a list of raw product dicts: {name, description, price_usd,
    image_url, product_url, retailer}.
    """

    def __init__(self, api_key: str | None = None):
        settings = get_settings()
        self._api_key = api_key or settings.firecrawl_api_key
        self._max = settings.web_source_max_results
        self._timeout = settings.web_source_timeout_seconds

    async def search_products(self, query: str) -> list[dict]:
        return await asyncio.wait_for(
            asyncio.to_thread(self._search_blocking, query), timeout=self._timeout
        )

    def _search_blocking(self, query: str) -> list[dict]:
        from firecrawl import FirecrawlApp

        app = FirecrawlApp(api_key=self._api_key)
        result = app.search(
            query,
            limit=self._max,
            scrape_options={
                "formats": ["extract"],
                "extract": {
                    "schema": PRODUCT_EXTRACT_SCHEMA,
                    "prompt": "Extract purchasable gift products on this page.",
                },
            },
        )
        products: list[dict] = []
        data = getattr(result, "data", result) or []
        for item in data:
            extract = (item.get("extract") if isinstance(item, dict) else None) or {}
            products.extend(extract.get("products", []))
        return products[: self._max]
