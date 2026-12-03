from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.crud import crud_user
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin


async def register(db: AsyncSession, data: UserCreate) -> User:
    email = data.email.lower()
    existing = await crud_user.get_user_by_email(db, email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )
    user = await crud_user.create_user(
        db,
        email=email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name.strip(),
    )
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate(db: AsyncSession, data: UserLogin) -> User:
    user = await crud_user.get_user_by_email(db, data.email.lower())
    if user is None or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is inactive")
    return user
