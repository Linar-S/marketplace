from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.crud import crud_cart, crud_order, crud_payment, crud_product, crud_user
from app.integrations.paytest.client import (
    PayTestError,
    PayTestUnavailable,
    create_payment,
    get_payment,
)
from app.models.user import User
from app.schemas.payment import PaymentSessionOut, PaymentStatusOut
from app.services.order import build_order_from_cart, get_user_order, push_order


async def start_checkout(db: AsyncSession, user: User) -> PaymentSessionOut:
    """Validate the cart and create a payment session in PayTest.

    No order is created here: the cart stays untouched until PayTest confirms
    the payment and calls the webhook.
    """
    cart = await crud_cart.get_cart(db, user.id)
    if cart is None or not cart.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")

    products = await crud_product.get_products_by_ids(
        db, [item.product_id for item in cart.items]
    )
    by_id = {product.id: product for product in products}

    total = Decimal("0.00")
    for item in cart.items:
        product = by_id.get(item.product_id)
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A product in the cart is no longer available",
            )
        if item.quantity > product.stock:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Not enough stock for {product.name}",
            )
        total += Decimal(product.price) * item.quantity
    total = total.quantize(Decimal("0.01"))

    try:
        provider = await create_payment(
            amount=total,
            description="Оплата заказа в Marketplace",
            callback_url=settings.paytest_callback_url,
            return_url=f"{settings.frontend_base_url.rstrip('/')}/orders?paid=1",
        )
    except PayTestUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment service is unavailable",
        ) from exc
    except PayTestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment service error",
        ) from exc

    provider_payment_id = provider.get("payment_id")
    checkout_url = provider.get("checkout_url")
    if not isinstance(provider_payment_id, str) or not provider_payment_id:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment service returned an invalid payment id",
        )
    if not isinstance(checkout_url, str) or not checkout_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment service returned an invalid checkout url",
        )

    currency = str(provider.get("currency") or "RUB")
    crud_payment.add(
        db,
        user_id=user.id,
        provider_payment_id=provider_payment_id,
        amount=total,
        currency=currency,
    )
    await db.commit()

    return PaymentSessionOut(
        payment_id=provider_payment_id,
        checkout_url=checkout_url,
        amount=total,
        currency=currency,
    )


async def handle_payment_webhook(db: AsyncSession, provider_payment_id: str):
    """Create the order after PayTest confirms a payment.

    The callback body is not trusted: the payment is re-read from PayTest and
    the amount is compared with the amount stored when the session was created.
    """
    payment = await crud_payment.get_by_provider_id(
        db, provider_payment_id, for_update=True
    )
    if payment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )

    if payment.order_id is not None:
        order = await crud_order.get_order_by_id(db, payment.order_id)
        if order is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Payment is linked to a missing order",
            )
        return order

    try:
        provider = await get_payment(provider_payment_id)
    except PayTestUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment service is unavailable",
        ) from exc
    except PayTestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment service error",
        ) from exc

    if provider.get("status") != "paid":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Payment is not completed",
        )

    try:
        provider_amount = Decimal(str(provider.get("amount")))
    except (InvalidOperation, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment service returned an invalid amount",
        ) from exc

    if provider_amount != payment.amount:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Payment amount does not match the order amount",
        )

    user = await crud_user.get_user_by_id(db, payment.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found or inactive",
        )

    order = await build_order_from_cart(db, user)

    payment.status = "paid"
    payment.order_id = order.id
    payment.paid_at = datetime.now(timezone.utc)
    await db.commit()

    # The order and the payment are stored; a 1C outage must not undo them.
    await push_order(db, order.id, required=False)
    return await get_user_order(db, user, order.id)


async def get_user_payment(
    db: AsyncSession, user: User, provider_payment_id: str
) -> PaymentStatusOut:
    payment = await crud_payment.get_for_user(db, provider_payment_id, user.id)
    if payment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )
    return PaymentStatusOut(
        payment_id=payment.provider_payment_id,
        status=payment.status,
        order_id=payment.order_id,
        amount=payment.amount,
        currency=payment.currency,
    )
