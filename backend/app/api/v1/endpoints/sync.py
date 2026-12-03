from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from importlib import import_module

from app.api.deps import get_db, require_sync_key
from app.schemas.catalog import ProductSyncOut

_onec_client = import_module("app.integrations.1c.client")
_onec_sync = import_module("app.integrations.1c.sync")
OneCError = _onec_client.OneCError
OneCNotConfigured = _onec_client.OneCNotConfigured
sync_products = _onec_sync.sync_products

router = APIRouter()


@router.post("/sync/products", response_model=ProductSyncOut)
async def sync_products_from_1c(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_sync_key),
) -> dict[str, int]:
    try:
        return await sync_products(db)
    except OneCNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="1C is not configured") from exc
    except OneCError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
