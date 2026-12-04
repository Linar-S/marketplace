from decimal import Decimal
from importlib import import_module

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import crud_cart, crud_order, crud_product
from app.models.order import Order, OrderItem
from app.models.user import User

_onec_client = import_module("app.integrations.1c.client")
_onec_sync = import_module("app.integrations.1c.sync")
OneCError = _onec_client.OneCError
OneCNotConfigured = _onec_client.OneCNotConfigured
push_order = _onec_sync.push_order


async def list_user_orders(db: AsyncSession, user: User) -> list[Order]:
    return await crud_order.list_orders(db, user.id)


async def get_user_order(db: AsyncSession, user: User, order_id: int) -> Order:
    order = await crud_order.get_order(db, order_id, user.id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


async def build_order_from_cart(db: AsyncSession, user: User) -> Order:
    """Turn the user's cart into an order without committing.

    The caller is responsible for the transaction. The payment webhook uses
    this to write the order and the payment status in one commit.
    """
    cart = await crud_cart.get_cart(db, user.id)
    if cart is None or not cart.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")

    products = await crud_product.get_products_for_update(
        db, [item.product_id for item in cart.items]
    )
    by_id = {product.id: product for product in products}

    order = Order(user_id=user.id, status="placed", total=Decimal("0.00"), onec_status="pending")
    db.add(order)
    await db.flush()

    total = Decimal("0.00")
    for item in list(cart.items):
        product = by_id.get(item.product_id)
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A product in the cart is no longer available",
            )
        if item.quantity > product.stock:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Not enough stock for {product.name}",
            )
        product.stock -= item.quantity
        price = Decimal(product.price)
        total += price * item.quantity
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                sku=product.sku,
                quantity=item.quantity,
                price=price,
            )
        )

    order.total = total.quantize(Decimal("0.01"))
    await crud_cart.clear_cart(db, cart)
    return order


async def create_order_from_cart(db: AsyncSession, user: User) -> Order:
    """Create an order immediately (admin/manual flow, not the storefront)."""
    order = await build_order_from_cart(db, user)
    await db.commit()

    # The order is already stored. A 1C outage must not roll the purchase back.
    await push_order(db, order.id, required=False)
    return await get_user_order(db, user, order.id)


async def retry_order_sync(db: AsyncSession, user: User, order_id: int) -> Order:
    order = await get_user_order(db, user, order_id)
    try:
        await push_order(db, order.id, required=True)
    except OneCNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="1C is not configured") from exc
    except OneCError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return await get_user_order(db, user, order.id)
