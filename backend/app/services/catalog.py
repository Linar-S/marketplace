from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import crud_product
from app.models.catalog import Category, Product


async def fetch_products(
    db: AsyncSession,
    *,
    limit: int = 20,
    offset: int = 0,
    search: str | None = None,
    category_id: int | None = None,
) -> dict[str, object]:
    return await crud_product.get_products(
        db,
        limit=limit,
        offset=offset,
        search=search,
        category_id=category_id,
    )


async def fetch_product(db: AsyncSession, slug: str) -> Product | None:
    return await crud_product.get_product_by_slug(db, slug)


async def fetch_categories(db: AsyncSession) -> list[Category]:
    return await crud_product.get_categories(db)
