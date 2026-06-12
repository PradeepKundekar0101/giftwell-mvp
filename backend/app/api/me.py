from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_user
from app.db.models import Product, Recommendation, SavedProduct, Search, User
from app.db.session import get_db
from app.schemas.me import (
    SaveProductRequest,
    SavedProductOut,
    SearchDetail,
    SearchSummary,
)

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/saved", response_model=list[SavedProductOut])
async def list_saved(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    rows = (
        await db.execute(
            select(SavedProduct)
            .options(selectinload(SavedProduct.product))
            .where(SavedProduct.user_id == user.id)
            .order_by(SavedProduct.created_at.desc())
        )
    ).scalars().all()
    return rows


@router.post("/saved", response_model=SavedProductOut, status_code=201)
async def save_product(
    body: SaveProductRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    product = (
        await db.execute(select(Product).where(Product.id == body.product_id))
    ).scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="product not found")
    existing = (
        await db.execute(
            select(SavedProduct)
            .options(selectinload(SavedProduct.product))
            .where(
                SavedProduct.user_id == user.id,
                SavedProduct.product_id == body.product_id,
            )
        )
    ).scalar_one_or_none()
    if existing:
        return existing
    saved = SavedProduct(user_id=user.id, product_id=body.product_id)
    db.add(saved)
    await db.commit()
    saved = (
        await db.execute(
            select(SavedProduct)
            .options(selectinload(SavedProduct.product))
            .where(SavedProduct.id == saved.id)
        )
    ).scalar_one()
    return saved


@router.delete("/saved/{product_id}", status_code=204)
async def unsave_product(
    product_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(SavedProduct).where(
                SavedProduct.user_id == user.id,
                SavedProduct.product_id == product_id,
            )
        )
    ).scalar_one_or_none()
    if row:
        await db.delete(row)
        await db.commit()
    return None


@router.get("/searches", response_model=list[SearchSummary])
async def list_searches(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    rows = (
        await db.execute(
            select(Search)
            .where(Search.user_id == user.id)
            .order_by(Search.created_at.desc())
        )
    ).scalars().all()
    return rows


@router.get("/searches/{search_id}", response_model=SearchDetail)
async def get_search(
    search_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    search = (
        await db.execute(
            select(Search)
            .options(
                selectinload(Search.recommendations).selectinload(
                    Recommendation.product
                )
            )
            .where(Search.id == search_id, Search.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not search:
        raise HTTPException(status_code=404, detail="search not found")
    search.recommendations.sort(key=lambda r: r.rank)
    return search
