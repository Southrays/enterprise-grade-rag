from fastapi import APIRouter

from app.ai.agent import send_message
from app.ai.schemas import MessageRequest

router = APIRouter(prefix="/api/v1", tags=["chat"])

@router.post("/chat")
async def chat(request: MessageRequest):
    response = await send_message(request)
    return {"Response": response}