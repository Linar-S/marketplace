import json
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import redis_client
from app.crud import crud_cart, crud_product
from app.models.cart import CartItem
from app.models.catalog import Product
from app.models.user import User
from app.schemas.cart import CartItemOut, CartOut

GUEST_CART_TTL_SECONDS = 14 * 24 * 60 * 60


def _guest_key(token: str) -> str:
    return f"cart:guest:{token}"


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


def _line(product: Product, quantity: int) -> CartItemOut:
    price = Decimal(product.price)
    return CartItemOut(
        product_id=product.id,
        name=product.name,
        slug=product.slug,
        price=price,
        stock=product.stock,
        quantity=quantity,
        line_total=_money(price * quantity),
    )


def _cart_out(lines: list[CartItemOut]) -> CartOut:
    total = sum((line.line_total for line in lines), Decimal("0.00"))
    return CartOut(items=lines, total=_money(total))


async def _read_guest(token: str) -> list[dict[str, int]]:
    try:
        raw = await redis_client.get(_guest_key(token))
    except RedisError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cart storage is unavailable",
        ) from exc
    if not raw:
        return []
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return []
    items: list[dict[str, int]] = []
    for item in payload.get("items", []):
        quantity = int(item["quantity"])
        if quantity > 0:
            items.append({"product_id": int(item["product_id"]), "quantity": quantity})
    return items


async def _write_guest(token: str, items: list[dict[str, int]]) -> None:
    try:
        key = _guest_key(token)
        if not items:
            await redis_client.delete(key)
            return
        await redis_client.set(key, json.dumps({"items": items}), ex=GUEST_CART_TTL_SECONDS)
    except RedisError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cart storage is unavailable",
        ) from exc


async def _require_product(db: AsyncSession, product_id: int) -> Product:
    product = await crud_product.get_product_by_id(db, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


def _ensure_stock(product: Product, quantity: int) -> None:
    if quantity > product.stock:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Not enough stock for {product.name}",
        )


async def _from_pairs(db: AsyncSession, pairs: list[tuple[int, int]]) -> CartOut:
    products = await crud_product.get_products_by_ids(db, [product_id for product_id, _ in pairs])
    by_id = {product.id: product for product in products}
    lines = [
        _line(by_id[product_id], quantity)
        for product_id, quantity in pairs
        if product_id in by_id and quantity > 0
    ]
    return _cart_out(lines)


def _require_guest_token(token: str | None) -> str:
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Cart-Token header is required for a guest cart",
        )
    return token


async def get_cart(db: AsyncSession, user: User | None, token: str | None) -> CartOut:
    if user is not None:
        cart = await crud_cart.get_cart(db, user.id)
        if cart is None:
            return _cart_out([])
        return await _from_pairs(db, [(item.product_id, item.quantity) for item in cart.items])
    if token is None:
        return _cart_out([])
    guest_items = await _read_guest(token)
    return await _from_pairs(db, [(item["product_id"], item["quantity"]) for item in guest_items])


async def add_item(
    db: AsyncSession,
    user: User | None,
    token: str | None,
    product_id: int,
    quantity: int,
) -> CartOut:
    product = await _require_product(db, product_id)
    if user is not None:
        cart = await crud_cart.get_or_create_cart(db, user.id)
        existing = await crud_cart.get_item(db, cart.id, product.id)
        current = existing.quantity if existing is not None else 0
        new_quantity = current + quantity
        _ensure_stock(product, new_quantity)
        if existing is None:
            db.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=new_quantity))
        else:
            existing.quantity = new_quantity
        cart.updated_at = datetime.now(timezone.utc)
        await db.commit()
        return await get_cart(db, user, token)

    guest_token = _require_guest_token(token)
    items = await _read_guest(guest_token)
    found = next((item for item in items if item["product_id"] == product.id), None)
    current = found["quantity"] if found is not None else 0
    new_quantity = current + quantity
    _ensure_stock(product, new_quantity)
    if found is None:
        items.append({"product_id": product.id, "quantity": new_quantity})
    else:
        found["quantity"] = new_quantity
    await _write_guest(guest_token, items)
    return await get_cart(db, None, guest_token)


async def set_quantity(
    db: AsyncSession,
    user: User | None,
    token: str | None,
    product_id: int,
    quantity: int,
) -> CartOut:
    product = await _require_product(db, product_id) if quantity > 0 else None
    if product is not None:
        _ensure_stock(product, quantity)

    if user is not None:
        cart = await crud_cart.get_cart(db, user.id)
        if cart is None:
            if quantity == 0:
                return _cart_out([])
            cart = await crud_cart.get_or_create_cart(db, user.id)
        existing = await crud_cart.get_item(db, cart.id, product_id)
        if quantity == 0:
            if existing is not None:
                await db.delete(existing)
        elif existing is None:
            db.add(CartItem(cart_id=cart.id, product_id=product_id, quantity=quantity))
        else:
            existing.quantity = quantity
        cart.updated_at = datetime.now(timezone.utc)
        await db.commit()
        return await get_cart(db, user, token)

    guest_token = _require_guest_token(token)
    items = await _read_guest(guest_token)
    kept = [item for item in items if item["product_id"] != product_id]
    if quantity > 0:
        kept.append({"product_id": product_id, "quantity": quantity})
    await _write_guest(guest_token, kept)
    return await get_cart(db, None, guest_token)


async def merge_guest_cart(db: AsyncSession, user: User, token: str | None) -> CartOut:
    if token is None:
        return await get_cart(db, user, None)
    guest_items = await _read_guest(token)
    if not guest_items:
        return await get_cart(db, user, token)

    cart = await crud_cart.get_or_create_cart(db, user.id)
    products = {
        product.id: product
        for product in await crud_product.get_products_by_ids(
            db, [item["product_id"] for item in guest_items]
        )
    }
    for item in guest_items:
        product = products.get(item["product_id"])
        if product is None or product.stock <= 0:
            continue
        existing = await crud_cart.get_item(db, cart.id, product.id)
        current = existing.quantity if existing is not None else 0
        new_quantity = min(current + item["quantity"], product.stock)
        if new_quantity <= 0:
            continue
        if existing is None:
            db.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=new_quantity))
        else:
            existing.quantity = new_quantity
    cart.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await _write_guest(token, [])
    return await get_cart(db, user, token)
