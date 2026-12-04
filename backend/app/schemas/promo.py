from decimal import Decimal

from pydantic import BaseModel, Field


class PromoPreviewIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)


class PromoPreviewOut(BaseModel):
    code: str
    product_id: int
    product_name: str
    discount_percent: int
    subtotal: Decimal
    discount_amount: Decimal
    total: Decimal
