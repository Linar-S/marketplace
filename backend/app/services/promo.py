from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import crud_cart, crud_promo, crud_product
from app.models.catalog import Product
from app.models.promo import PromoCode
from app.models.user import User
from app.schemas.promo import PromoPreviewOut


@dataclass
class CartPricing:
    products: dict[int, Product]
    subtotal: Decimal
    discount: Decimal
    total: Decimal
    promo: PromoCode | None


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


async def get_cart_pricing(
    db: AsyncSession,
    user: User,
    promo_code: str | None = None,
) -> CartPricing:
    cart = await crud_cart.get_cart(db, user.id)
    if cart is None or not cart.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")

    products = await crud_product.get_products_by_ids(
        db, [item.product_id for item in cart.items]
    )
    by_id = {product.id: product for product in products}

    subtotal = Decimal("0.00")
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
        subtotal += Decimal(product.price) * item.quantity
    subtotal = _money(subtotal)

    promo: PromoCode | None = None
    discount = Decimal("0.00")

    if promo_code:
        promo = await crud_promo.get_by_code(db, promo_code)
        if promo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Промокод не найден",
            )
        if promo.used_at is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Промокод уже использован",
            )

        product = by_id.get(promo.product_id)
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Промокод не подходит к товарам в корзине",
            )

        for item in cart.items:
            if item.product_id == promo.product_id:
                line = Decimal(product.price) * item.quantity
                discount = _money(line * Decimal(promo.discount_percent) / Decimal("100"))
                break

    return CartPricing(
        products=by_id,
        subtotal=subtotal,
        discount=discount,
        total=_money(subtotal - discount),
        promo=promo,
    )


async def preview_promo(
    db: AsyncSession,
    user: User,
    code: str,
) -> PromoPreviewOut:
    pricing = await get_cart_pricing(db, user, promo_code=code)
    promo = pricing.promo
    assert promo is not None
    product = pricing.products[promo.product_id]
    return PromoPreviewOut(
        code=promo.code,
        product_id=product.id,
        product_name=product.name,
        discount_percent=promo.discount_percent,
        subtotal=pricing.subtotal,
        discount_amount=pricing.discount,
        total=pricing.total,
    )
