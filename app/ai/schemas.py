from pydantic import BaseModel


class MessageRequest(BaseModel):
    query: str
    conversation_id: str

class ChatResult(BaseModel):
    response: str
    token_usage: dict[str, int]
    model_name: str