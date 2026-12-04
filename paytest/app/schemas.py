from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, HttpUrl, field_validator


class PaymentCreateIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="RUB", min_length=3, max_length=3)
    description: str = Field(default="", max_length=255)
    callback_url: HttpUrl
    return_url: HttpUrl

    @field_validator("amount")
    @classmethod
    def _amount_must_be_reasonable(cls, value: Decimal) -> Decimal:
        if value > Decimal("100000000.00"):
            raise ValueError("Amount is too large")
        return value.quantize(Decimal("0.01"))


class CardIn(BaseModel):
    card_number: str = Field(min_length=13, max_length=32)
    expiry: str = Field(min_length=4, max_length=7)
    cvv: str = Field(min_length=3, max_length=4)
    cardholder: str | None = Field(default=None, max_length=255)


class PaymentOut(BaseModel):
    payment_id: str
    status: str
    amount: Decimal
    currency: str
    description: str
    checkout_url: str
    card_last4: str | None = None
    card_brand: str | None = None
    order_id: str | None = None
    created_at: datetime | str
    paid_at: datetime | str | None = None


class ConfirmOut(BaseModel):
    payment_id: str
    status: str
    order_id: str | None = None
    return_url: str
    message: str
    warning: str | None = None


class HealthOut(BaseModel):
    status: str
    service: str
    today: date
