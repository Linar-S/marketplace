from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.order import Order
from app.models.user import User
from app.schemas.order import OrderListOut, OrderOut
from app.services.order import checkout, get_user_order, list_user_orders, retry_order_sync

router = APIRouter()


@router.get("", response_model=OrderListOut)
async def list_orders(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict[str, list[Order]]:
    return {"items": await list_user_orders(db, user)}


@router.post("/checkout", response_model=OrderOut, status_code=201)
async def create_order(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> Order:
    return await checkout(db, user)


@router.get("/{order_id}", response_model=OrderOut)
async def read_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Order:
    return await get_user_order(db, user, order_id)


@router.post("/{order_id}/sync", response_model=OrderOut)
async def sync_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Order:
    return await retry_order_sync(db, user, order_id)
