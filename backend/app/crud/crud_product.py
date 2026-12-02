from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.catalog import Product

async def get_products(
    db: AsyncSession, 
    limit: int = 20, 
    offset: int = 0, 
    search: str | None = None,
    category_id: int | None = None
):
    stmt = select(Product)
    count_stmt = select(func.count()).select_from(Product)
    
    if search:
        stmt = stmt.where(Product.name.ilike(f"%{search}%"))
        count_stmt = count_stmt.where(Product.name.ilike(f"%{search}%"))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
        count_stmt = count_stmt.where(Product.category_id == category_id)
        
    total = (await db.execute(count_stmt)).scalar_one()
    items = (await db.execute(stmt.offset(offset).limit(limit))).scalars().all()
    return {"items": items, "total": total}

async def get_product_by_slug(db: AsyncSession, slug: str):
    result = await db.execute(select(Product).where(Product.slug == slug))
    return result.scalar_one_or_none()