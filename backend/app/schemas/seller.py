from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import ProductOut


class ShopIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class ShopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    created_at: datetime


class PublicShopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    created_at: datetime
    products: list[SellerProductOut] = []


class SellerProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock: int = Field(default=0, ge=0, le=1_000_000)
    category_id: int | None = None
    images: list[str] = Field(default_factory=list, max_length=5)


class SellerProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    stock: int | None = Field(default=None, ge=0, le=1_000_000)
    category_id: int | None = None
    images: list[str] | None = Field(default=None, max_length=5)


class SellerProductOut(ProductOut):
    pass


class PromoCodeIn(BaseModel):
    code: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    discount_percent: int = Field(ge=1, le=90)


class PromoCodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    discount_percent: int
    created_at: datetime
    used_at: datetime | None = None
    used_by_user_id: int | None = None
    order_id: int | None = None
