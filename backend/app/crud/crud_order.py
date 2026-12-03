from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.order import Order


def _order_query():
    return (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.user))
        .execution_options(populate_existing=True)
    )


async def get_order(db: AsyncSession, order_id: int, user_id: int) -> Order | None:
    result = await db.execute(_order_query().where(Order.id == order_id, Order.user_id == user_id))
    return result.scalar_one_or_none()


async def get_order_by_id(db: AsyncSession, order_id: int) -> Order | None:
    result = await db.execute(_order_query().where(Order.id == order_id))
    return result.scalar_one_or_none()


async def list_orders(db: AsyncSession, user_id: int) -> list[Order]:
    result = await db.execute(_order_query().where(Order.user_id == user_id).order_by(Order.created_at.desc()))
    return list(result.scalars().all())
