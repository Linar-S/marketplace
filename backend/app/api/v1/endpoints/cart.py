from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_cart_token, get_current_user, get_db, get_optional_user
from app.models.user import User
from app.schemas.cart import CartItemIn, CartOut, CartQuantityIn
from app.services import cart as cart_service

router = APIRouter()


@router.get("", response_model=CartOut)
async def read_cart(
    user: User | None = Depends(get_optional_user),
    token: str | None = Depends(get_cart_token),
    db: AsyncSession = Depends(get_db),
) -> CartOut:
    return await cart_service.get_cart(db, user, token)


@router.post("/items", response_model=CartOut)
async def add_cart_item(
    payload: CartItemIn,
    user: User | None = Depends(get_optional_user),
    token: str | None = Depends(get_cart_token),
    db: AsyncSession = Depends(get_db),
) -> CartOut:
    return await cart_service.add_item(db, user, token, payload.product_id, payload.quantity)


@router.patch("/items/{product_id}", response_model=CartOut)
async def update_cart_item(
    product_id: int,
    payload: CartQuantityIn,
    user: User | None = Depends(get_optional_user),
    token: str | None = Depends(get_cart_token),
    db: AsyncSession = Depends(get_db),
) -> CartOut:
    return await cart_service.set_quantity(db, user, token, product_id, payload.quantity)


@router.delete("/items/{product_id}", response_model=CartOut)
async def delete_cart_item(
    product_id: int,
    user: User | None = Depends(get_optional_user),
    token: str | None = Depends(get_cart_token),
    db: AsyncSession = Depends(get_db),
) -> CartOut:
    return await cart_service.set_quantity(db, user, token, product_id, 0)


@router.post("/merge", response_model=CartOut)
async def merge_cart(
    user: User = Depends(get_current_user),
    token: str | None = Depends(get_cart_token),
    db: AsyncSession = Depends(get_db),
) -> CartOut:
    return await cart_service.merge_guest_cart(db, user, token)
