from decimal import Decimal

from pydantic import BaseModel, Field


class CartItemIn(BaseModel):
    product_id: int
    quantity: int = Field(ge=1, le=999)


class CartQuantityIn(BaseModel):
    quantity: int = Field(ge=0, le=999)


class CartItemOut(BaseModel):
    product_id: int
    name: str
    slug: str
    price: Decimal
    stock: int
    quantity: int
    line_total: Decimal


class CartOut(BaseModel):
    items: list[CartItemOut]
    total: Decimal
