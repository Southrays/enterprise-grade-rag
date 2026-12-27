from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.schemas.usage import UsageSummary
from app.database.connection import get_db
from app.database.models import Profile
from app.services.usage import get_usage_summary

router = APIRouter(prefix="/api/v1", tags=["usage"])


@router.get("/usage", response_model=UsageSummary)
async def usage(
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await get_usage_summary(
        db=db,
        user_id=current_user.id,
        monthly_token_limit=current_user.monthly_token_limit,
    )