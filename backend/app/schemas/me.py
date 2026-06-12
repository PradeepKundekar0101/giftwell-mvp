from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.product import ProductOut


class SaveProductRequest(BaseModel):
    product_id: str


class SavedProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    product: ProductOut


class RecommendationDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rank: int
    reason: str
    product: ProductOut


class SearchSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    input: dict
    created_at: datetime


class SearchDetail(SearchSummary):
    recommendations: list[RecommendationDetail]
