from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment


async def get_by_provider_id(
    db: AsyncSession,
    provider_payment_id: str,
    *,
    for_update: bool = False,
) -> Payment | None:
    statement = (
        select(Payment)
        .where(Payment.provider_payment_id == provider_payment_id)
        .execution_options(populate_existing=True)
    )
    if for_update:
        statement = statement.with_for_update()
    result = await db.execute(statement)
    return result.scalar_one_or_none()


async def get_for_user(
    db: AsyncSession,
    provider_payment_id: str,
    user_id: int,
) -> Payment | None:
    result = await db.execute(
        select(Payment).where(
            Payment.provider_payment_id == provider_payment_id,
            Payment.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


def add(
    db: AsyncSession,
    *,
    user_id: int,
    provider_payment_id: str,
    amount,
    currency: str,
) -> Payment:
    payment = Payment(
        user_id=user_id,
        provider_payment_id=provider_payment_id,
        amount=amount,
        currency=currency,
        status="pending",
    )
    db.add(payment)
    return payment
