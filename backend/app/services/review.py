from __future__ import annotations

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import crud_product, crud_review
from app.models.catalog import Product
from app.models.order import Order, OrderItem
from app.models.review import Review
from app.models.user import User
from app.schemas.review import ReviewIn, ReviewOut, ReviewsOut


async def _purchased_order_id(
    db: AsyncSession, user_id: int, product_id: int
) -> int | None:
    result = await db.execute(
        select(Order.id)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .where(
            Order.user_id == user_id,
            OrderItem.product_id == product_id,
            Order.status == "placed",
        )
        .order_by(Order.id.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


def _review_out(review: Review) -> ReviewOut:
    return ReviewOut(
        id=review.id,
        rating=review.rating,
        comment=review.comment,
        user_name=review.user.full_name if review.user is not None else "Покупатель",
        created_at=review.created_at,
    )


async def _get_product(db: AsyncSession, slug: str) -> Product:
    product = await crud_product.get_product_by_slug(db, slug)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


async def list_reviews(
    db: AsyncSession,
    slug: str,
    user: User | None,
) -> ReviewsOut:
    product = await _get_product(db, slug)
    reviews = await crud_review.list_for_product(db, product.id)

    can_review = False
    if user is not None:
        existing = await crud_review.get_for_user_product(db, user.id, product.id)
        if existing is None:
            can_review = await _purchased_order_id(db, user.id, product.id) is not None

    return ReviewsOut(
        items=[_review_out(review) for review in reviews],
        can_review=can_review,
    )


async def create_review(
    db: AsyncSession,
    user: User,
    slug: str,
    payload: ReviewIn,
) -> ReviewOut:
    product = await _get_product(db, slug)

    existing = await crud_review.get_for_user_product(db, user.id, product.id)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Вы уже оценили этот товар",
        )

    order_id = await _purchased_order_id(db, user.id, product.id)
    if order_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Оценить товар можно только после покупки",
        )

    comment = (payload.comment or "").strip() or None
    review = crud_review.add(
        db,
        product_id=product.id,
        user_id=user.id,
        order_id=order_id,
        rating=payload.rating,
        comment=comment,
    )
    await db.flush()

    average, count = await crud_review.aggregates(db, product.id)
    product.rating_average = Decimal(str(round(average, 2)))
    product.rating_count = count
    await db.commit()
    await db.refresh(review)
    review.user = user
    return _review_out(review)
