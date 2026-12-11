from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver

from app.ai.prompts import SYSTEM_PROMPT
from app.ai.schemas import MessageRequest
from app.ai.tools import tools
from app.api.v1.monitoring.logger import logger
from app.config import settings

checkpointer = InMemorySaver()

model =ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=settings.groq_api_key
)

agent = create_agent(
    model=model,
    tools=tools,
    system_prompt=SYSTEM_PROMPT,
    checkpointer=checkpointer,
)


async def send_message(request: MessageRequest) -> str:
    try:
        logger.debug("Invoking Chat Agent")

        config: RunnableConfig = {"configurable": {"thread_id": request.conversation_id}}

        response = await agent.ainvoke(
            {"messages": [HumanMessage(content=request.query)]}, config
        )

        logger.debug("Chat Agent Invokation Successful")

        return response['messages'][-1].text

    except Exception:
        logger.exception("Chat agent invocation failed")
        raise