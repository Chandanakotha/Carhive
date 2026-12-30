from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import read_access_token
from app.db.session import get_db
from app.models.models import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> User:
    email = read_access_token(token)
    user = await db.scalar(select(User).where(User.email == email)) if email else None
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please log in again",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_dealer(user: User = Depends(get_current_user)) -> User:
    if user.role not in (UserRole.DEALER, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Only car owners can do this")
    return user
