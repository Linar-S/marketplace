from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.promo import PromoCode


async def get_by_code(
    db: AsyncSession,
    code: str,
    *,
    for_update: bool = False,
) -> PromoCode | None:
    statement = (
        select(PromoCode)
        .where(PromoCode.code == code.upper())
        .execution_options(populate_existing=True)
    )
    if for_update:
        statement = statement.with_for_update()
    result = await db.execute(statement)
    return result.scalar_one_or_none()


async def get_for_product(db: AsyncSession, product_id: int) -> list[PromoCode]:
    result = await db.execute(
        select(PromoCode)
        .where(PromoCode.product_id == product_id)
        .order_by(PromoCode.created_at.desc(), PromoCode.id.desc())
    )
    return list(result.scalars().all())


async def get_by_id(db: AsyncSession, promo_id: int) -> PromoCode | None:
    result = await db.execute(select(PromoCode).where(PromoCode.id == promo_id))
    return result.scalar_one_or_none()


def add(
    db: AsyncSession,
    *,
    product_id: int,
    code: str,
    discount_percent: int,
) -> PromoCode:
    promo = PromoCode(
        product_id=product_id,
        code=code.upper(),
        discount_percent=discount_percent,
    )
    db.add(promo)
    return promo
