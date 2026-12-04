from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_optional_user
from app.models.user import User
from app.schemas.seller import (
    PromoCodeIn,
    PromoCodeOut,
    SellerProductIn,
    SellerProductOut,
    SellerProductUpdate,
    ShopIn,
    ShopOut,
    PublicShopOut,
)
from app.services import seller as seller_service

router = APIRouter()


@router.get("/shop/public/{slug}", response_model=PublicShopOut)
async def read_public_shop(
    slug: str,
    db: AsyncSession = Depends(get_db),
) -> PublicShopOut:
    shop = await seller_service.get_public_shop(db, slug)
    if shop is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Магазин не найден")
    products = await seller_service.list_public_shop_products(db, shop)
    return PublicShopOut(
        id=shop.id,
        name=shop.name,
        slug=shop.slug,
        created_at=shop.created_at,
        products=[SellerProductOut.model_validate(p) for p in products],
    )


@router.get("/shop", response_model=ShopOut | None)
async def read_shop(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ShopOut | None:
    return await seller_service.get_shop(db, user)


@router.put("/shop", response_model=ShopOut)
async def upsert_shop(
    payload: ShopIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ShopOut:
    return await seller_service.save_shop(db, user, payload)


@router.get("/products", response_model=list[SellerProductOut])
async def read_products(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    shop = await seller_service.get_shop(db, user)
    if shop is None:
        return []
    return await seller_service.list_seller_products(db, shop)


@router.post("/products", response_model=SellerProductOut, status_code=status.HTTP_201_CREATED)
async def create_product(
    payload: SellerProductIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await seller_service.create_seller_product(db, user, payload)


@router.patch("/products/{product_id}", response_model=SellerProductOut)
async def update_product(
    product_id: int,
    payload: SellerProductUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await seller_service.update_seller_product(db, user, product_id, payload)


@router.get("/products/{product_id}/promo-codes", response_model=list[PromoCodeOut])
async def read_promo_codes(
    product_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await seller_service.list_promos(db, user, product_id)


@router.post(
    "/products/{product_id}/promo-codes",
    response_model=PromoCodeOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_promo_code(
    product_id: int,
    payload: PromoCodeIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await seller_service.create_promo(db, user, product_id, payload)
