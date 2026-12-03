from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.catalog import Category, Product
from app.schemas.catalog import CategoryOut, ProductListOut, ProductOut
from app.services.catalog import fetch_categories, fetch_product, fetch_products

router = APIRouter()


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(db: AsyncSession = Depends(get_db)) -> list[Category]:
    return await fetch_categories(db)


@router.get("/products", response_model=ProductListOut)
async def list_products(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=200),
    category_id: int | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    return await fetch_products(
        db,
        limit=limit,
        offset=offset,
        search=search,
        category_id=category_id,
    )


@router.get("/products/{slug}", response_model=ProductOut)
async def get_product(slug: str, db: AsyncSession = Depends(get_db)) -> Product:
    product = await fetch_product(db, slug)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product
