from decimal import Decimal

from pydantic import BaseModel


class PaymentSessionOut(BaseModel):
    payment_id: str
    checkout_url: str
    amount: Decimal
    currency: str


class PaymentWebhookIn(BaseModel):
    payment_id: str
    status: str | None = None
    amount: str | None = None


class PaymentStatusOut(BaseModel):
    payment_id: str
    status: str
    order_id: int | None
    amount: Decimal
    currency: str
