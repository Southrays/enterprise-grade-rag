from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agent import AgentGraph, send_message
from app.ai.schemas import ChatResult, MessageRequest
from app.api.v1.dependencies.agent import get_chat_agent
from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.dependencies.usage import verify_usage_limit
from app.database.connection import get_db
from app.database.models import Profile
from app.services.conversations import get_owned_conversation
from app.services.messages import persist_chat_messages
from app.services.usage import record_usage

router = APIRouter(prefix="/api/v1", tags=["chat"])

@router.post("/chat")
async def chat(
    request: MessageRequest,
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[None, Depends(verify_usage_limit)],
    chat_agent: Annotated[AgentGraph, Depends(get_chat_agent)]
):
    conversation = await get_owned_conversation(
        db=db,
        conversation_id=request.conversation_id,
        user_id=current_user.id,
    )

    result: ChatResult = await send_message(
        request,
        user_id=current_user.id,
        agent=chat_agent
    )

    conversation.updated_at = datetime.now(UTC)

    # Persist the user message and assistant response.
    await persist_chat_messages(
        db=db,
        user_id=current_user.id,
        conversation_id=conversation.id,
        user_message=request.query,
        assistant_message=result.response,
        model_name=result.model_name,
        token_usage=result.token_usage,
    )

    await record_usage(
        db=db,
        user_id=current_user.id,
        model_name=result.model_name,
        token_usage=result.token_usage,
    )

    return {"response": result.response}