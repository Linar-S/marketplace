from __future__ import annotations

import re
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import crud_product, crud_shop
from app.models.catalog import Product
from app.models.shop import Shop
from app.models.user import User
from app.schemas.seller import PromoCodeIn, SellerProductIn, SellerProductUpdate, ShopIn
from app.services.media import save_product_images
from app.services.search import transliterate


def slugify(text: str, fallback: str = "shop") -> str:
    base = transliterate(text)
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    return base[:80] or fallback


async def _unique_slug(db: AsyncSession, model, base: str) -> str:
    candidate = base
    suffix = 2
    while True:
        result = await db.execute(select(model.id).where(model.slug == candidate))
        if result.scalar_one_or_none() is None:
            return candidate
        candidate = f"{base}-{suffix}"
        suffix += 1


async def get_shop(db: AsyncSession, user: User) -> Shop | None:
    return await crud_shop.get_by_user(db, user.id)


async def save_shop(db: AsyncSession, user: User, payload: ShopIn) -> Shop:
    name = payload.name.strip()
    shop = await crud_shop.get_by_user(db, user.id)
    if shop is None:
        slug = await _unique_slug(db, Shop, slugify(name, fallback=f"shop-{user.id}"))
        shop = crud_shop.add(db, user_id=user.id, name=name, slug=slug)
    else:
        shop.name = name
    await db.commit()
    await db.refresh(shop)
    return shop


async def list_seller_products(db: AsyncSession, shop: Shop) -> list[Product]:
    return await crud_product.get_products_for_shop(db, shop.id)


async def create_seller_product(
    db: AsyncSession,
    user: User,
    payload: SellerProductIn,
) -> Product:
    shop = await crud_shop.get_by_user(db, user.id)
    if shop is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Сначала создайте магазин",
        )

    if payload.category_id is not None:
        categories = await crud_product.get_categories(db)
        if not any(category.id == payload.category_id for category in categories):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category not found",
            )

    slug = await _unique_slug(db, Product, slugify(payload.name, fallback="product"))
    images = save_product_images(payload.images)
    product = Product(
        name=payload.name.strip(),
        slug=slug,
        description=(payload.description or "").strip() or None,
        price=payload.price,
        stock=payload.stock,
        category_id=payload.category_id,
        shop_id=shop.id,
        images=images,
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    product.shop = shop
    return product


async def update_seller_product(
    db: AsyncSession,
    user: User,
    product_id: int,
    payload: SellerProductUpdate,
) -> Product:
    shop = await crud_shop.get_by_user(db, user.id)
    if shop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found")

    product = await crud_product.get_product_for_shop(db, product_id, shop.id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    data = payload.model_dump(exclude_unset=True)
    if "images" in data:
        product.images = save_product_images(data.pop("images"))
    if "name" in data:
        product.name = data.pop("name").strip()
    if "description" in data:
        product.description = (data.pop("description") or "").strip() or None
    if "category_id" in data and data["category_id"] is not None:
        categories = await crud_product.get_categories(db)
        if not any(category.id == data["category_id"] for category in categories):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category not found",
            )
    for field, value in data.items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)
    product.shop = shop
    return product


async def create_promo(
    db: AsyncSession,
    user: User,
    product_id: int,
    payload: PromoCodeIn,
):
    shop = await crud_shop.get_by_user(db, user.id)
    if shop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found")

    product = await crud_product.get_product_for_shop(db, product_id, shop.id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    from app.crud import crud_promo

    existing = await crud_promo.get_by_code(db, payload.code)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Такой промокод уже существует",
        )

    promo = crud_promo.add(
        db,
        product_id=product.id,
        code=payload.code,
        discount_percent=payload.discount_percent,
    )
    await db.commit()
    await db.refresh(promo)
    return promo


async def list_promos(db: AsyncSession, user: User, product_id: int):
    from app.crud import crud_promo

    shop = await crud_shop.get_by_user(db, user.id)
    if shop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found")
    product = await crud_product.get_product_for_shop(db, product_id, shop.id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return await crud_promo.get_for_product(db, product.id)


async def get_public_shop(db: AsyncSession, slug: str) -> Shop | None:
    """Get shop by slug for public viewing."""
    return await crud_shop.get_by_slug(db, slug)


async def list_public_shop_products(db: AsyncSession, shop: Shop) -> list[Product]:
    """Get products for public shop view (with shop loaded)."""
    return await crud_product.get_products_for_shop(db, shop.id)


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))
