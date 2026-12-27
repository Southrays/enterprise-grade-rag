from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies.authentication import get_current_user
from app.database.connection import get_db
from app.database.models import Profile
from app.services.usage import check_monthly_token_limit


async def verify_usage_limit(
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    await check_monthly_token_limit(
        db=db,
        user_id=current_user.id,
        monthly_token_limit=current_user.monthly_token_limit,
    )