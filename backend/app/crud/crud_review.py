from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.review import Review


async def list_for_product(db: AsyncSession, product_id: int) -> list[Review]:
    result = await db.execute(
        select(Review)
        .where(Review.product_id == product_id)
        .options(selectinload(Review.user))
        .order_by(Review.created_at.desc(), Review.id.desc())
    )
    return list(result.scalars().all())


async def get_for_user_product(
    db: AsyncSession, user_id: int, product_id: int
) -> Review | None:
    result = await db.execute(
        select(Review).where(
            Review.user_id == user_id,
            Review.product_id == product_id,
        )
    )
    return result.scalar_one_or_none()


async def aggregates(db: AsyncSession, product_id: int) -> tuple[float, int]:
    result = await db.execute(
        select(func.avg(Review.rating), func.count(Review.id)).where(
            Review.product_id == product_id
        )
    )
    average, count = result.one()
    return float(average or 0), int(count or 0)


def add(
    db: AsyncSession,
    *,
    product_id: int,
    user_id: int,
    order_id: int | None,
    rating: int,
    comment: str | None,
) -> Review:
    review = Review(
        product_id=product_id,
        user_id=user_id,
        order_id=order_id,
        rating=rating,
        comment=comment,
    )
    db.add(review)
    return review
