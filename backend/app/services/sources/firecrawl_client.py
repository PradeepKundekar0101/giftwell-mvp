import asyncio
import logging
import re
from urllib.parse import urlparse

from app.config import get_settings

logger = logging.getLogger("giftwell.firecrawl")

_RETAILER_SUFFIX = re.compile(
    r"\s*[-|–]\s*(etsy|walmart|ebay|target|ikea|amazon\.com|amazon|best\s?buy)\s*$",
    re.IGNORECASE,
)


def _clean_title(title: str | None) -> str | None:
    """Tidy keyword-stuffed marketplace titles into a clean product name."""
    if not title:
        return title
    t = _RETAILER_SUFFIX.sub("", title).strip()
    # Etsy/Walmart titles are often comma-separated keyword lists; the first
    # segment is the actual product name.
    if len(t) > 60 and "," in t:
        t = t.split(",")[0].strip()
    return t or title

# Per-domain URL path markers that identify an actual product listing page
# (as opposed to a search results / category / "market" page).
PRODUCT_PATTERNS: dict[str, tuple[str, ...]] = {
    "amazon.com": ("/dp/", "/gp/product/"),
    "ebay.com": ("/itm/",),
    "etsy.com": ("/listing/",),
    "walmart.com": ("/ip/",),
    "target.com": ("/p/",),
    "bestbuy.com": ("/site/",),
    "ikea.com": ("/p/",),
}


def _host(url: str) -> str:
    return (urlparse(url).netloc or "").lower().removeprefix("www.").removeprefix("us.")


def _domain(url: str) -> str | None:
    return _host(url) or None


class FirecrawlClient:
    """FireCrawl (v4) web product search.

    Two phases for real, shoppable results:
      1. search (fast) restricted to ecommerce domains, then keep ONLY actual
         product-listing URLs (not search/category pages);
      2. scrape those pages concurrently to pull the real product image
         (og:image), title and (best-effort) price.

    Returns raw dicts: {name, description, price_usd, image_url, product_url,
    retailer}.
    """

    def __init__(self, api_key: str | None = None):
        settings = get_settings()
        self._api_key = api_key or settings.firecrawl_api_key
        self._max = settings.web_source_max_results
        self._timeout = settings.web_source_timeout_seconds
        self._domains = settings.web_domains_list

    async def search_products(self, query: str) -> list[dict]:
        items = await asyncio.wait_for(
            asyncio.to_thread(self._search_blocking, query), timeout=self._timeout
        )
        if not items:
            return []
        return await self._enrich(items)

    # --- phase 1: search + product-URL filter ---

    def _search_blocking(self, query: str) -> list[dict]:
        from firecrawl import FirecrawlApp

        app = FirecrawlApp(api_key=self._api_key)
        kwargs: dict = {"limit": max(self._max * 2, 12), "sources": ["web"]}
        if self._domains:
            kwargs["include_domains"] = self._domains
        result = app.search(query, **kwargs)

        out: list[dict] = []
        for r in (result.web or []):
            url = getattr(r, "url", None)
            if not url or not self._is_product_url(url):
                continue
            out.append(
                {
                    "name": _clean_title((getattr(r, "title", "") or "").strip()),
                    "description": (getattr(r, "description", "") or "").strip(),
                    "product_url": url,
                    "retailer": _domain(url),
                }
            )
            if len(out) >= self._max:
                break
        return out

    # --- phase 2: scrape product pages for real image / title / price ---

    async def _enrich(self, items: list[dict]) -> list[dict]:
        # Scrape all product pages fully concurrently (bounded by self._max).
        sem = asyncio.Semaphore(max(1, len(items)))

        async def one(item: dict) -> dict:
            async with sem:
                try:
                    data = await asyncio.wait_for(
                        asyncio.to_thread(self._scrape_blocking, item["product_url"]),
                        timeout=self._timeout,
                    )
                except Exception as exc:
                    logger.info("scrape failed for %s: %s", item["product_url"], exc)
                    data = {}
            return {
                "name": data.get("title") or item["name"],
                "description": data.get("description") or item["description"],
                "price_usd": data.get("price"),
                "image_url": data.get("image"),
                "product_url": item["product_url"],
                "retailer": item["retailer"],
            }

        results = await asyncio.gather(*(one(i) for i in items))
        # Keep only items that ended up with a real product image.
        return [r for r in results if r.get("image_url")]

    def _scrape_blocking(self, url: str) -> dict:
        from firecrawl import FirecrawlApp

        app = FirecrawlApp(api_key=self._api_key)
        doc = app.scrape(url, formats=["markdown"])
        md = getattr(doc, "metadata", None)
        data = md if isinstance(md, dict) else (getattr(md, "__dict__", {}) or {})

        def g(*keys: str):
            for k in keys:
                v = data.get(k) if isinstance(data, dict) else getattr(md, k, None)
                if v:
                    return v
            return None

        price = None
        raw_price = g("og_price_amount", "product_price_amount", "price")
        try:
            price = float(str(raw_price).replace(",", "")) if raw_price else None
        except (TypeError, ValueError):
            price = None

        return {
            "title": _clean_title(g("og_title", "title")),
            "description": g("og_description", "description"),
            "image": g("og_image", "ogImage"),
            "price": price,
        }

    # --- helpers ---

    def _is_product_url(self, url: str) -> bool:
        host = _host(url)
        path = (urlparse(url).path or "").lower()
        for domain, patterns in PRODUCT_PATTERNS.items():
            if host == domain or host.endswith("." + domain):
                return any(p in path for p in patterns)
        return False

    def _in_allowlist(self, url: str) -> bool:
        host = _host(url)
        return any(host == d or host.endswith("." + d) for d in self._domains)
