import asyncio

from sqlalchemy import select

from app.db.models import Product
from app.db.session import SessionLocal
from app.seed.data import SEED_PRODUCTS


async def seed() -> int:
    inserted = 0
    async with SessionLocal() as db:
        for item in SEED_PRODUCTS:
            exists = (
                await db.execute(
                    select(Product).where(Product.product_url == item["product_url"])
                )
            ).scalar_one_or_none()
            if exists:
                continue
            db.add(Product(**item))
            inserted += 1
        await db.commit()
    return inserted


if __name__ == "__main__":
    count = asyncio.run(seed())
    print(f"Seeded {count} products")
