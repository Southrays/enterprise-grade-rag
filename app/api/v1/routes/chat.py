from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agent import send_message
from app.ai.schemas import ChatResult, MessageRequest
from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.dependencies.usage import verify_usage_limit
from app.database.connection import get_db
from app.database.models import Profile
from app.services.usage import record_usage

router = APIRouter(prefix="/api/v1", tags=["chat"])

@router.post("/chat")
async def chat(
    request: MessageRequest,
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[None, Depends(verify_usage_limit)]
):
    result: ChatResult = await send_message(
        request,
        user_id=current_user.id,
    )

    await record_usage(
        db=db,
        user_id=current_user.id,
        model_name=result.model_name,
        token_usage=result.token_usage,
    )

    return {"response": result.response}