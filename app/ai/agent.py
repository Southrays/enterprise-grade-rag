from typing import Any
from uuid import UUID

from langchain.agents import create_agent
from langchain.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langchain_groq import ChatGroq
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from app.ai.prompts import SYSTEM_PROMPT
from app.ai.schemas import ChatResult, MessageRequest
from app.ai.tools import tools
from app.api.v1.monitoring.logger import logger
from app.config import settings

MODEL_NAME = "openai/gpt-oss-120b"

type AgentGraph = CompiledStateGraph[Any, Any, Any, Any]

model =ChatGroq(
    model=MODEL_NAME,
    api_key=settings.groq_api_key
)

def create_chat_agent(
    checkpointer: BaseCheckpointSaver,
) -> AgentGraph:

    return create_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )


async def send_message(
        request: MessageRequest, 
        user_id: UUID, 
        agent: AgentGraph
) -> ChatResult:
    
    try:
        logger.debug("Invoking Chat Agent")

        thread_id = f"{user_id}:{request.conversation_id}"

        config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

        response = await agent.ainvoke(
            {"messages": [HumanMessage(content=request.query)]}, config
        )

        # Find the final AI response, rather than a tool message.
        final_message = next(
            message
            for message in reversed(response["messages"])
            if isinstance(message, AIMessage)
        )

        usage = final_message.usage_metadata

        if not usage:
            raise RuntimeError("Token usage metadata was not returned by the model.")

        token_usage = {
            "input_tokens": usage["input_tokens"],
            "output_tokens": usage["output_tokens"],
            "total_tokens": usage["total_tokens"],
        }


        logger.debug("Chat Agent Invokation Successful")
        logger.info("Token usage: %s", token_usage)

        return ChatResult(
            response=final_message.text,
            token_usage=token_usage,
            model_name=MODEL_NAME
        )

    except Exception:
        logger.exception("Chat agent invocation failed")
        raise