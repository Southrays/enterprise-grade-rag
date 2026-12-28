from uuid import UUID

from pydantic import BaseModel


class MessageRequest(BaseModel):
    query: str
    conversation_id: UUID

class ChatResult(BaseModel):
    response: str
    token_usage: dict[str, int]
    model_name: str