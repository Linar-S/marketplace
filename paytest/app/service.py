from __future__ import annotations

from decimal import Decimal

import httpx

from app.config import Settings
from app.schemas import CardIn
from app.store import PaymentRecord, PaymentStore
from app.validation import (
    CardValidationError,
    is_declined_test_card,
    validate_card,
)


class PaymentNotFound(LookupError):
    pass


class PaymentCallbackError(RuntimeError):
    pass


async def notify_marketplace(settings: Settings, payment: PaymentRecord) -> str | None:
    """Tell the marketplace that a payment was confirmed.

    The marketplace is expected to call PayTest back and verify the payment
    before creating an order, so this callback is only a trigger.
    """
    payload = {
        "payment_id": payment.id,
        "status": payment.status,
        "amount": str(payment.amount),
    }
    try:
        async with httpx.AsyncClient(timeout=settings.paytest_callback_timeout_seconds) as client:
            response = await client.post(
                payment.callback_url,
                json=payload,
                headers={"X-PayTest-Key": settings.paytest_api_key},
            )
    except httpx.HTTPError as exc:
        raise PaymentCallbackError(f"Marketplace is unavailable: {exc}") from exc

    if response.status_code >= 400:
        raise PaymentCallbackError(
            f"Marketplace rejected the callback: {response.status_code} {response.text[:200]}"
        )

    try:
        body = response.json()
    except ValueError:
        return None
    order_id = body.get("order_id") if isinstance(body, dict) else None
    return str(order_id) if order_id is not None else None


async def _try_notify(settings: Settings, store: PaymentStore, payment: PaymentRecord) -> tuple[str | None, str | None]:
    try:
        order_id = await notify_marketplace(settings, payment)
    except PaymentCallbackError as exc:
        return None, (
            "Оплата прошла, но магазин пока не подтвердил заказ. "
            f"Повторите подтверждение позже. ({exc})"
        )

    if order_id is not None:
        store.set_order_id(payment.id, order_id)
    return order_id, None


async def confirm_payment(
    settings: Settings,
    store: PaymentStore,
    payment_id: str,
    card: CardIn,
) -> dict:
    payment = store.get(payment_id)
    if payment is None:
        raise PaymentNotFound(payment_id)

    if payment.status == "paid":
        order_id = payment.order_id
        warning = None
        if order_id is None:
            order_id, warning = await _try_notify(settings, store, payment)
        return {
            "payment_id": payment.id,
            "status": "paid",
            "order_id": order_id,
            "return_url": payment.return_url,
            "message": "Платёж уже подтверждён",
            "warning": warning,
        }

    details = validate_card(card.card_number, card.expiry, card.cvv)

    if is_declined_test_card(details.number):
        store.mark_declined(payment.id, "Тестовая карта с окончанием 0000 отклонена")
        return {
            "payment_id": payment.id,
            "status": "declined",
            "order_id": None,
            "return_url": payment.return_url,
            "message": "Карта отклонена банком (тестовая карта 4242 4242 4242 0000)",
            "warning": None,
        }

    store.mark_paid(
        payment.id,
        card_last4=details.last4,
        card_brand=details.brand,
    )
    updated = store.get(payment.id)
    order_id, warning = await _try_notify(settings, store, updated)

    return {
        "payment_id": updated.id,
        "status": "paid",
        "order_id": order_id,
        "return_url": updated.return_url,
        "message": "Оплата подтверждена",
        "warning": warning,
    }
