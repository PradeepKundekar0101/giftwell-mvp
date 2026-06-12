"""Real, relevant product imagery via the Openverse API (keyless, CC images).

Used to enrich catalog and web candidates with a photo so every card has an
image. Results are cached in-process; failures fall back to a name placeholder.
"""

import asyncio
import logging
from urllib.parse import quote

import httpx

logger = logging.getLogger("giftwell.images")

_OPENVERSE = "https://api.openverse.org/v1/images/"
_UA = "GiftWell/0.1 (+https://giftwell.example)"
_cache: dict[str, str | None] = {}

# Words that make image queries too specific / noisy.
_STOPWORDS = {
    "set", "kit", "of", "the", "and", "a", "an", "your", "own", "trio", "box",
    "bundle", "double", "mini", "the", "for", "with", "best", "good", "gift",
    "gifts", "ideas", "guide", "reddit", "youtube", "amazon", "under",
}


def placeholder(name: str) -> str:
    text = quote(name.replace(" ", "+"), safe="+")
    return f"https://placehold.co/600x400/E8EEFB/016BFD?text={text}"


def _clean(term: str) -> str:
    words = [w for w in term.lower().replace("-", " ").split() if w.isalnum()]
    words = [w for w in words if w not in _STOPWORDS]
    return " ".join(words[:3])


async def _query_openverse(client: httpx.AsyncClient, q: str) -> str | None:
    if not q:
        return None
    try:
        resp = await client.get(
            _OPENVERSE,
            params={"q": q, "page_size": 1, "mature": "false"},
            headers={"User-Agent": _UA},
            timeout=6.0,
        )
        resp.raise_for_status()
        results = resp.json().get("results") or []
        if results:
            return results[0].get("thumbnail") or results[0].get("url")
    except Exception as exc:  # network / rate-limit / parse
        logger.info("openverse query failed for %r: %s", q, exc)
    return None


async def search_image(terms: list[str], fallback_name: str) -> str:
    """Return a real image URL for the first term that yields a hit.

    `terms` are tried in order (most specific first); each is cleaned to a few
    keywords. Falls back to a branded name placeholder.
    """
    cleaned = [c for c in (_clean(t) for t in terms) if c]
    cache_key = "|".join(cleaned)
    if cache_key in _cache:
        return _cache[cache_key] or placeholder(fallback_name)

    result: str | None = None
    async with httpx.AsyncClient() as client:
        for q in cleaned:
            result = await _query_openverse(client, q)
            if result:
                break

    _cache[cache_key] = result
    return result or placeholder(fallback_name)


async def search_images_bulk(jobs: list[tuple[list[str], str]]) -> list[str]:
    """Resolve many image searches concurrently. `jobs` = [(terms, fallback)]."""
    return await asyncio.gather(*(search_image(t, f) for t, f in jobs))
