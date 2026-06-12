import asyncio

from sqlalchemy import select

from app.db.models import Product
from app.db.session import SessionLocal
from app.seed.data import SEED_PRODUCTS

# Fields refreshed on an existing seed row when re-running the loader.
_UPDATABLE = (
    "name", "description", "price_cents", "currency", "category",
    "occasion_tags", "recipient_tags", "vibe_tags", "image_url", "retailer",
)


async def seed() -> tuple[int, int]:
    """Insert new seed products, refresh existing ones (matched by product_url).

    Returns (inserted, updated).
    """
    inserted = updated = 0
    async with SessionLocal() as db:
        for item in SEED_PRODUCTS:
            existing = (
                await db.execute(
                    select(Product).where(Product.product_url == item["product_url"])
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
