import asyncio
import logging

from app.config import get_settings

logger = logging.getLogger("giftwell.firecrawl")

# JSON schema describing products extracted from a page.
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
                "required": ["name"],
            },
        }
    },
    "required": ["products"],
}

EXTRACT_PROMPT = "Extract purchasable gift products listed on this page."


class FirecrawlClient:
    """Thin async wrapper over firecrawl-py (v4) search + JSON extraction.

    Returns a list of raw product dicts: {name, description, price_usd,
    image_url, product_url, retailer}.
    """

    def __init__(self, api_key: str | None = None):
        settings = get_settings()
        self._api_key = api_key or settings.firecrawl_api_key
        self._max = settings.web_source_max_results
        self._timeout = settings.web_source_timeout_seconds

    async def search_products(self, query: str) -> list[dict]:
        # Hard ceiling slightly above FireCrawl's own timeout as a safety net.
        return await asyncio.wait_for(
            asyncio.to_thread(self._search_blocking, query),
            timeout=self._timeout + 15,
        )

    def _search_blocking(self, query: str) -> list[dict]:
        from firecrawl import FirecrawlApp
        from firecrawl.v2.types import JsonFormat, ScrapeOptions

        app = FirecrawlApp(api_key=self._api_key)
        json_format = JsonFormat(
            type="json", prompt=EXTRACT_PROMPT, schema=PRODUCT_EXTRACT_SCHEMA
        )
        result = app.search(
            query,
            limit=self._max,
            sources=["web"],
            scrape_options=ScrapeOptions(
                formats=[json_format],
                only_main_content=True,
                timeout=self._timeout * 1000,
            ),
        )

        products: list[dict] = []
        for doc in (result.web or []):
            # `Document.json` collides with pydantic's BaseModel.json() method;
            # when extraction is empty the attribute is the method, not a dict.
            data = getattr(doc, "json", None)
            if not isinstance(data, dict):
                continue
            page_url = self._page_url(doc)
            for raw in data.get("products", []):
                if not isinstance(raw, dict):
                    continue
                # Fall back to the page URL if the product link is missing.
                raw.setdefault("product_url", page_url)
                if not raw.get("product_url"):
                    continue
                products.append(raw)
        return products[: self._max]

    @staticmethod
    def _page_url(doc) -> str | None:
        md = getattr(doc, "metadata", None)
        if md is None:
            return None
        return getattr(md, "source_url", None) or getattr(md, "url", None)
