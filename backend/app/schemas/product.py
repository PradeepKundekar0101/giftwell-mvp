from pydantic import BaseModel, ConfigDict, Field


class ProductBase(BaseModel):
    name: str
    description: str = ""
    price_cents: int | None = None
    currency: str = "USD"
    category: str = ""
    occasion_tags: list[str] = Field(default_factory=list)
    recipient_tags: list[str] = Field(default_factory=list)
    vibe_tags: list[str] = Field(default_factory=list)
    image_url: str | None = None
    product_url: str | None = None
    retailer: str | None = None
    in_stock: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price_cents: int | None = None
    currency: str | None = None
    category: str | None = None
    occasion_tags: list[str] | None = None
    recipient_tags: list[str] | None = None
    vibe_tags: list[str] | None = None
    image_url: str | None = None
    product_url: str | None = None
    retailer: str | None = None
    in_stock: bool | None = None


class ProductOut(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source: str
