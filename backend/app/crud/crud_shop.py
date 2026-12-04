from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.shop import Shop


async def get_by_user(db: AsyncSession, user_id: int) -> Shop | None:
    result = await db.execute(select(Shop).where(Shop.user_id == user_id))
    return result.scalar_one_or_none()


async def get_by_slug(db: AsyncSession, slug: str) -> Shop | None:
    result = await db.execute(select(Shop).where(Shop.slug == slug))
    return result.scalar_one_or_none()


def add(db: AsyncSession, *, user_id: int, name: str, slug: str) -> Shop:
    shop = Shop(user_id=user_id, name=name, slug=slug)
    db.add(shop)
    return shop
