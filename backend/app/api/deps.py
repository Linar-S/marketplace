import secrets
import uuid

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.crud import crud_user
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    if credentials is None:
        return None
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user = await crud_user.get_user_by_id(db, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User is inactive or missing")
    return user


async def get_current_user(user: User | None = Depends(get_optional_user)) -> User:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user


async def get_cart_token(x_cart_token: str | None = Header(default=None)) -> str | None:
    if x_cart_token is None or x_cart_token == "":
        return None
    try:
        uuid.UUID(x_cart_token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="X-Cart-Token must be a UUID") from exc
    return x_cart_token


async def require_sync_key(x_sync_key: str | None = Header(default=None)) -> None:
    expected = settings.sync_api_key
    if not expected:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="1C sync is not configured")
    if x_sync_key is None or not secrets.compare_digest(x_sync_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid sync key")


async def require_paytest_key(x_paytest_key: str | None = Header(default=None)) -> None:
    expected = settings.paytest_api_key
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PayTest integration is not configured",
        )
    if x_paytest_key is None or not secrets.compare_digest(x_paytest_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid PayTest key")


__all__ = [
    "get_cart_token",
    "get_current_user",
    "get_db",
    "get_optional_user",
    "require_paytest_key",
    "require_sync_key",
]
