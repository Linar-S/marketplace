from sqlalchemy.ext.asyncio import AsyncSession
from app.crud import crud_product

async def fetch_products(db: AsyncSession, **kwargs):
    return await crud_product.get_products(db, **kwargs)

async def fetch_product(db: AsyncSession, slug: str):
    return await crud_product.get_product_by_slug(db, slug)