import asyncio

from sqlalchemy import select

from app.db.models import Product
from app.db.session import SessionLocal
from app.services.images import search_images_bulk
from app.seed.data import SEED_PRODUCTS

# Fields refreshed on an existing seed row when re-running the loader. Matched by
# name (stable) so the product_url can change without creating duplicates.
_UPDATABLE = (
    "description", "price_cents", "currency", "category",
    "occasion_tags", "recipient_tags", "vibe_tags", "image_url", "retailer",
    "product_url",
)


async def _resolve_images() -> list[str]:
    """Fetch a real photo per seed product (concurrently), name placeholder on miss."""
    jobs = [
        ([p["name"], p["category"], "gift"], p["name"]) for p in SEED_PRODUCTS
    ]
    return await search_images_bulk(jobs)


async def seed() -> tuple[int, int]:
    """Insert new seed products, refresh existing ones (matched by product_url).

    Each product gets a real Openverse photo where available. Returns
    (inserted, updated).
    """
    images = await _resolve_images()
    inserted = updated = 0
    async with SessionLocal() as db:
        for item, image_url in zip(SEED_PRODUCTS, images):
            item = {**item, "image_url": image_url}
            existing = (
                await db.execute(
                    select(Product).where(Product.name == item["name"])
                )
            ).scalar_one_or_none()
            if existing:
                for field in _UPDATABLE:
                    setattr(existing, field, item[field])
                updated += 1
            else:
                db.add(Product(**item))
                inserted += 1
        await db.commit()
    return inserted, updated


if __name__ == "__main__":
    ins, upd = asyncio.run(seed())
    print(f"Seeded {ins} new products, refreshed {upd} existing")
