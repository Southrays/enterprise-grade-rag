from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.schemas.conversations import (
    ConversationCreate,
    ConversationRename,
    ConversationResponse,
)
from app.api.v1.schemas.messages import MessageResponse
from app.database.connection import get_db
from app.database.models import Profile
from app.services.conversations import (
    create_conversation,
    get_owned_conversation,
    list_conversations,
    rename_conversation,
)
from app.services.messages import get_conversation_messages

router = APIRouter(
    prefix="/api/v1/conversations",
    tags=["conversations"],
)


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_new_conversation(
    request: ConversationCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await create_conversation(
        db=db,
        user_id=current_user.id,
        title=request.title,
    )


@router.get("", response_model=list[ConversationResponse])
async def get_conversations(
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await list_conversations(
        db=db,
        user_id=current_user.id,
        limit=limit,
        offset=offset,
    )


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: UUID,
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await get_owned_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )


@router.patch("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation_title(
    conversation_id: UUID,
    request: ConversationRename,
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    conversation = await get_owned_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    return await rename_conversation(
        db=db,
        conversation=conversation,
        title=request.title,
    )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_conversation(
    conversation_id: UUID,
    request: Request,
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    conversation = await get_owned_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    # Delete LangGraph's saved conversation state.
    thread_id = f"{current_user.id}:{conversation.id}"

    await request.app.state.checkpointer.adelete_thread(thread_id)

    # Delete the application's conversation record.
    await db.delete(conversation)
    await db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)




@router.get(
    "/{conversation_id}/messages",
    response_model=list[MessageResponse],
)
async def get_messages(
    conversation_id: UUID,
    current_user: Annotated[Profile, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    # Verify that the conversation belongs to the authenticated user.
    await get_owned_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    # Retrieve the conversation's messages.
    return await get_conversation_messages(
        db=db,
        conversation_id=conversation_id,
        limit=limit,
        offset=offset,
    )