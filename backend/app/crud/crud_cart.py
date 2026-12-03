from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart import Cart, CartItem


async def get_cart(db: AsyncSession, user_id: int) -> Cart | None:
    result = await db.execute(
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(selectinload(Cart.items))
        # Always reload items from the database: after a DELETE/UPDATE in the
        # same session the identity map may still hold the old collection.
        .execution_options(populate_existing=True)
    )
    return result.scalar_one_or_none()


async def get_or_create_cart(db: AsyncSession, user_id: int) -> Cart:
    cart = await get_cart(db, user_id)
    if cart is not None:
        return cart
    cart = Cart(user_id=user_id, updated_at=datetime.now(timezone.utc))
    db.add(cart)
    await db.flush()
    return cart


async def get_item(db: AsyncSession, cart_id: int, product_id: int) -> CartItem | None:
    result = await db.execute(
        select(CartItem).where(CartItem.cart_id == cart_id, CartItem.product_id == product_id)
    )
    return result.scalar_one_or_none()


async def clear_cart(db: AsyncSession, cart: Cart) -> None:
    await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
    cart.updated_at = datetime.now(timezone.utc)
    await db.flush()
