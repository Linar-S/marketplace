from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.catalog import Category, Product

async def seed_data(db: AsyncSession):
    existing = (await db.execute(select(Category).limit(1))).scalar_one_or_none()
    if existing:
        return

    electronics = Category(name="Электроника", slug="electronics")
    clothing = Category(name="Одежда", slug="clothing")
    db.add_all([electronics, clothing])
    await db.flush()

    db.add_all([
        Product(name="Смартфон", slug="smartphone", price=29990, stock=10, category_id=electronics.id),
        Product(name="Ноутбук", slug="laptop", price=79990, stock=5, category_id=electronics.id),
        Product(name="Футболка", slug="tshirt", price=1490, stock=50, category_id=clothing.id),
    ])
    await db.commit()