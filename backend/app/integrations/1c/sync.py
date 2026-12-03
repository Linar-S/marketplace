import re
from decimal import Decimal, InvalidOperation
from importlib import import_module

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.crud import crud_order, crud_product
from app.models.catalog import Product
from app.models.order import Order

_onec_client = import_module("app.integrations.1c.client")
OneCClient = _onec_client.OneCClient
OneCError = _onec_client.OneCError
OneCNotConfigured = _onec_client.OneCNotConfigured

_SLUG_CLEAN = re.compile(r"[^\w]+", flags=re.UNICODE)


def _rows(payload: dict | list) -> list[dict]:
    # 1C OData wraps rows in "value"; a plain HTTP service may return a list.
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    value = payload.get("value", [])
    if isinstance(value, list):
        return [row for row in value if isinstance(row, dict)]
    return []


def _text(row: dict, *keys: str) -> str:
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _money(value: object) -> Decimal:
    amount = Decimal(str(value if value not in (None, "") else "0"))
    return amount.quantize(Decimal("0.01"))


def _stock(value: object) -> int:
    if value in (None, ""):
        return 0
    return max(0, int(Decimal(str(value))))


def _slug_base(name: str, external_id: str) -> str:
    cleaned = _SLUG_CLEAN.sub("-", name.lower()).strip("-")
    suffix = re.sub(r"[^a-z0-9]", "", external_id.lower())[:12] or "item"
    base = f"{cleaned}-{suffix}" if cleaned else suffix
    return base[:240]


async def _unique_slug(db: AsyncSession, name: str, external_id: str) -> str:
    base = _slug_base(name, external_id)
    slug = base
    suffix = 2
    while await crud_product.get_product_by_slug(db, slug) is not None:
        slug = f"{base}-{suffix}"[:255]
        suffix += 1
    return slug


async def _free_sku(db: AsyncSession, sku: str, product_id: int | None) -> str | None:
    if not sku:
        return None
    owner = await crud_product.get_product_by_sku(db, sku)
    if owner is None or owner.id == product_id:
        return sku[:64]
    return None


async def sync_products(db: AsyncSession) -> dict[str, int]:
    client = OneCClient()
    payload = await client.get_json(settings.onec_products_path)
    created = 0
    updated = 0
    skipped = 0

    for row in _rows(payload):
        external_id = _text(row, "Ref_Key", "external_id", "id")[:64]
        name = _text(row, "Description", "name", "Наименование")[:255]
        if not external_id or not name:
            skipped += 1
            continue
        try:
            price = _money(row.get("Цена", row.get("price", 0)))
            stock = _stock(row.get("Остаток", row.get("stock", 0)))
        except (InvalidOperation, ValueError):
            skipped += 1
            continue

        sku_raw = _text(row, "Артикул", "sku", "Code")
        product = await crud_product.get_product_by_external_id(db, external_id)
        sku = await _free_sku(db, sku_raw, product.id if product is not None else None)
        if product is None:
            db.add(
                Product(
                    name=name,
                    slug=await _unique_slug(db, name, external_id),
                    price=price,
                    stock=stock,
                    sku=sku,
                    external_id=external_id,
                    description=_text(row, "Комментарий", "description") or None,
                )
            )
            created += 1
            continue

        product.name = name
        product.price = price
        product.stock = stock
        product.sku = sku
        description = _text(row, "Комментарий", "description")
        if description:
            product.description = description
        updated += 1

    await db.commit()
    return {"created": created, "updated": updated, "skipped": skipped}


def _order_payload(order: Order, email: str) -> dict:
    return {
        "external_id": f"order-{order.id}",
        "customer_email": email,
        "total": str(order.total),
        "items": [
            {
                "sku": item.sku,
                "name": item.product_name,
                "quantity": item.quantity,
                "price": str(item.price),
            }
            for item in order.items
        ],
    }


def _onec_id(response: dict | list) -> str | None:
    if not isinstance(response, dict):
        return None
    value = response.get("Ref_Key") or response.get("id") or response.get("onec_id")
    if value is None:
        return None
    return str(value)[:64]


async def push_order(db: AsyncSession, order_id: int, *, required: bool = False) -> None:
    order = await crud_order.get_order_by_id(db, order_id)
    if order is None:
        return
    client = OneCClient()
    if not client.configured:
        if required:
            raise OneCNotConfigured("1C base URL is empty")
        return

    email = order.user.email if order.user is not None else ""
    try:
        response = await client.post_json(settings.onec_orders_path, _order_payload(order, email))
    except OneCError as exc:
        order.onec_status = "failed"
        order.onec_error = str(exc)[:500]
        await db.commit()
        if required:
            raise
        return

    order.onec_status = "synced"
    order.onec_id = _onec_id(response)
    order.onec_error = None
    await db.commit()
