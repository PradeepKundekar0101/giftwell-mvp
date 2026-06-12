import asyncio
import logging
from urllib.parse import urlparse

from app.config import get_settings

logger = logging.getLogger("giftwell.firecrawl")


def _domain(url: str) -> str | None:
    try:
        host = urlparse(url).netloc
        return host[4:] if host.startswith("www.") else host or None
    except Exception:
        return None


class FirecrawlClient:
    """Thin async wrapper over firecrawl-py (v4) web search.

    Uses search-only (no per-page scraping) for speed and reliability: a typical
    search returns in a few seconds, versus 30-45s when scraping every result.
    Returns raw product-ish dicts: {name, description, price_usd, image_url,
    product_url, retailer}. Prices/images aren't available from search metadata,
    so they're None (handled downstream).
    """

    def __init__(self, api_key: str | None = None):
        settings = get_settings()
        self._api_key = api_key or settings.firecrawl_api_key
        self._max = settings.web_source_max_results
        self._timeout = settings.web_source_timeout_seconds
        self._domains = settings.web_domains_list

    async def search_products(self, query: str) -> list[dict]:
        return await asyncio.wait_for(
            asyncio.to_thread(self._search_blocking, query),
            timeout=self._timeout,
        )

    def _search_blocking(self, query: str) -> list[dict]:
        from firecrawl import FirecrawlApp

        app = FirecrawlApp(api_key=self._api_key)
        kwargs = {"limit": self._max, "sources": ["web"]}
        if self._domains:
            kwargs["include_domains"] = self._domains
        result = app.search(query, **kwargs)

        products: list[dict] = []
        for r in (result.web or []):
            url = getattr(r, "url", None)
            if not url:
                continue
            # Hard guarantee: only keep results from allowlisted ecommerce
            # domains (include_domains is only a soft boost in FireCrawl).
            if self._domains and not self._in_allowlist(url):
                continue
            products.append(
                {
                    "name": (getattr(r, "title", "") or "").strip(),
                    "description": (getattr(r, "description", "") or "").strip(),
                    "price_usd": None,
                    "image_url": None,
                    "product_url": url,
                    "retailer": _domain(url),
                }
            )
        return products[: self._max]

    def _in_allowlist(self, url: str) -> bool:
        host = (urlparse(url).netloc or "").lower()
        return any(host == d or host.endswith("." + d) for d in self._domains)
