from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_sync_key
from app.integrations.1c.client import OneCError, OneCNotConfigured
from app.integrations.1c.sync import sync_products
from app.schemas.catalog import ProductSyncOut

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
