from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Message


async def persist_chat_messages(
    db: AsyncSession,
    user_id: UUID,
    conversation_id: UUID,
    user_message: str,
    assistant_message: str,
    model_name: str,
    token_usage: dict[str, int],
) -> None:
    messages = [
        Message(
            user_id=user_id,
            conversation_id=conversation_id,
            role="user",
            content=user_message,
        ),
        Message(
            user_id=user_id,
            conversation_id=conversation_id,
            role="assistant",
            content=assistant_message,
            metadata_={
                "model_name": model_name,
                "token_usage": token_usage,
            },
        ),
    ]

    db.add_all(messages)

    # Send pending INSERT statements to PostgreSQL
    # without committing the transaction yet.
    await db.flush()



async def get_conversation_messages(
    db: AsyncSession,
    conversation_id: UUID,
    limit: int = 50,
    offset: int = 0,
) -> list[Message]:

    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(
            Message.created_at.asc(),
            Message.id.asc(),
        )
        .limit(limit)
        .offset(offset)
    )

    result = await db.scalars(statement)

    return list(result.all())
