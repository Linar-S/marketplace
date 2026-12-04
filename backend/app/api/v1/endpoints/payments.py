from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, require_paytest_key
from app.models.user import User
from app.schemas.payment import PaymentStatusOut, PaymentWebhookIn
from app.services.payment import get_user_payment, handle_payment_webhook

router = APIRouter()


@router.post("/webhook")
async def payment_webhook(
    payload: PaymentWebhookIn,
    _: None = Depends(require_paytest_key),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Callback from PayTest API. The payment is verified server-to-server."""
    order = await handle_payment_webhook(db, payload.payment_id)
    return {"status": "ok", "order_id": order.id}


@router.get("/{payment_id}", response_model=PaymentStatusOut)
async def payment_status(
    payment_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentStatusOut:
    return await get_user_payment(db, user, payment_id)
