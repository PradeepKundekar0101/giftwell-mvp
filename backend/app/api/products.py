from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Product
from app.db.session import get_db
from app.schemas.product import ProductOut

router = APIRouter(prefix="/products", tags=["products"])


@router.get("")
async def list_products(
    db: AsyncSession = Depends(get_db),
    category: str | None = None,
    occasion: str | None = None,
    min_price_cents: int | None = None,
    max_price_cents: int | None = None,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    stmt = select(Product)
    if category:
        stmt = stmt.where(Product.category == category)
    if min_price_cents is not None:
        stmt = stmt.where(Product.price_cents >= min_price_cents)
    if max_price_cents is not None:
        stmt = stmt.where(Product.price_cents <= max_price_cents)
    if q:
        stmt = stmt.where(Product.name.ilike(f"%{q}%"))
    rows = (await db.execute(stmt.limit(limit).offset(offset))).scalars().all()
    # occasion is a JSON tag list: filter in Python
    if occasion:
        rows = [p for p in rows if occasion in (p.occasion_tags or [])]
    return {"items": [ProductOut.model_validate(p) for p in rows],
            "limit": limit, "offset": offset}


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: str, db: AsyncSession = Depends(get_db)):
    p = (
        await db.execute(select(Product).where(Product.id == product_id))
    ).scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404, detail="product not found")
    return p
