from fastapi import Request

from app.ai.agent import AgentGraph


def get_chat_agent(request: Request) -> AgentGraph:
    return request.app.state.chat_agent