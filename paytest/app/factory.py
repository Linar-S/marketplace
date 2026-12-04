from __future__ import annotations

import secrets
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.responses import HTMLResponse, JSONResponse

from app.config import Settings
from app.page import LANDING_PAGE, render_checkout_page
from app.schemas import CardIn, ConfirmOut, PaymentCreateIn, PaymentOut
from app.service import PaymentNotFound, confirm_payment
from app.store import PaymentRecord, PaymentStore
from app.validation import CardValidationError


def _payment_out(record: PaymentRecord, settings: Settings) -> PaymentOut:
    return PaymentOut(
        payment_id=record.id,
        status=record.status,
        amount=record.amount,
        currency=record.currency,
        description=record.description,
        checkout_url=f"{settings.paytest_public_base_url.rstrip('/')}/pay/{record.id}",
        card_last4=record.card_last4,
        card_brand=record.card_brand,
        order_id=record.order_id,
        created_at=record.created_at,
        paid_at=record.paid_at,
    )


def create_app(settings: Settings | None = None, store: PaymentStore | None = None) -> FastAPI:
    cfg = settings or Settings()
    payment_store = store or PaymentStore(cfg.paytest_database_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        payment_store.close()

    app = FastAPI(title="PayTest API", version="0.1.0", lifespan=lifespan)
    app.state.settings = cfg
    app.state.store = payment_store

    def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
        if x_api_key is None or not secrets.compare_digest(x_api_key, cfg.paytest_api_key):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid PayTest API key",
            )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "PayTest API"}

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def landing() -> str:
        return LANDING_PAGE

    @app.post(
        "/api/payments",
        response_model=PaymentOut,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_api_key)],
    )
    async def create_payment(payload: PaymentCreateIn) -> PaymentOut:
        payment_id = f"pt_{uuid4().hex}"
        record = payment_store.create(
            payment_id,
            amount=payload.amount,
            currency=payload.currency.upper(),
            description=payload.description,
            callback_url=str(payload.callback_url),
            return_url=str(payload.return_url),
        )
        return _payment_out(record, cfg)

    @app.get(
        "/api/payments/{payment_id}",
        response_model=PaymentOut,
        dependencies=[Depends(require_api_key)],
    )
    async def read_payment(payment_id: str) -> PaymentOut:
        record = payment_store.get(payment_id)
        if record is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
        return _payment_out(record, cfg)

    @app.post("/api/payments/{payment_id}/confirm")
    async def confirm(payment_id: str, card: CardIn):
        record = payment_store.get(payment_id)
        if record is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")

        try:
            result = await confirm_payment(cfg, payment_store, payment_id, card)
        except CardValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=exc.errors,
            ) from exc

        if result["status"] == "declined":
            return JSONResponse(status_code=status.HTTP_402_PAYMENT_REQUIRED, content=result)

        return ConfirmOut(**result)

    @app.get("/pay/{payment_id}", response_class=HTMLResponse, include_in_schema=False)
    async def checkout_page(payment_id: str) -> HTMLResponse:
        record = payment_store.get(payment_id)
        if record is None:
            return HTMLResponse(
                "<h1>Платёж не найден</h1><p><a href='/'>PayTest API</a></p>",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return HTMLResponse(render_checkout_page(record))

    return app
