from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Category, Product


async def get_products(
    db: AsyncSession,
    limit: int = 20,
    offset: int = 0,
    search: str | None = None,
    category_id: int | None = None,
) -> dict[str, object]:
    stmt = select(Product)
    count_stmt = select(func.count()).select_from(Product)

    if search:
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        stmt = stmt.where(Product.name.ilike(pattern, escape="\\"))
        count_stmt = count_stmt.where(Product.name.ilike(pattern, escape="\\"))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
        count_stmt = count_stmt.where(Product.category_id == category_id)

    total = (await db.execute(count_stmt)).scalar_one()
    items = (await db.execute(stmt.order_by(Product.id).offset(offset).limit(limit))).scalars().all()
    return {"items": items, "total": total}


async def get_product_by_slug(db: AsyncSession, slug: str) -> Product | None:
    result = await db.execute(select(Product).where(Product.slug == slug))
    return result.scalar_one_or_none()


async def get_product_by_id(db: AsyncSession, product_id: int) -> Product | None:
    result = await db.execute(select(Product).where(Product.id == product_id))
    return result.scalar_one_or_none()


async def get_product_by_sku(db: AsyncSession, sku: str) -> Product | None:
    result = await db.execute(select(Product).where(Product.sku == sku))
    return result.scalar_one_or_none()


async def get_product_by_external_id(db: AsyncSession, external_id: str) -> Product | None:
    result = await db.execute(select(Product).where(Product.external_id == external_id))
    return result.scalar_one_or_none()


async def get_products_by_ids(db: AsyncSession, product_ids: list[int]) -> list[Product]:
    if not product_ids:
        return []
    result = await db.execute(select(Product).where(Product.id.in_(product_ids)))
    return list(result.scalars().all())


async def get_products_for_update(db: AsyncSession, product_ids: list[int]) -> list[Product]:
    if not product_ids:
        return []
    result = await db.execute(select(Product).where(Product.id.in_(product_ids)).with_for_update())
    return list(result.scalars().all())


async def get_categories(db: AsyncSession) -> list[Category]:
    result = await db.execute(select(Category).order_by(Category.name))
    return list(result.scalars().all())
