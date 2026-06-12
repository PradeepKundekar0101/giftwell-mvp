from pydantic import BaseModel, Field, model_validator

from app.schemas.product import ProductOut


class RecommendationRequest(BaseModel):
    recipient_details: str = Field(min_length=1, max_length=2000)
    occasion: str = Field(min_length=1, max_length=120)
    relationship_type: str = Field(min_length=1, max_length=120)
    budget_min_cents: int = Field(ge=0)
    budget_max_cents: int = Field(ge=0)
    vibes: list[str] = Field(default_factory=list, max_length=20)
    count: int = Field(default=5, ge=1, le=12)
    sources: list[str] = Field(default_factory=lambda: ["catalog"])

    @model_validator(mode="after")
    def _check(self) -> "RecommendationRequest":
        if self.budget_max_cents < self.budget_min_cents:
            raise ValueError("budget_max_cents must be >= budget_min_cents")
        allowed = {"catalog", "web"}
        bad = [s for s in self.sources if s not in allowed]
        if bad:
            raise ValueError(f"invalid sources: {bad}; allowed: {sorted(allowed)}")
        if not self.sources:
            raise ValueError("sources must not be empty")
        return self


class RecommendationItem(BaseModel):
    rank: int
    reason: str
    product: ProductOut


class RecommendationResponse(BaseModel):
    search_id: str
    request: RecommendationRequest
    recommendations: list[RecommendationItem]
    degraded: bool = False
