from pydantic import BaseModel


class MessageRequest(BaseModel):
    query: str
    conversation_id: str