from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from httpx import AsyncClient as HTTPXAsyncClient
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg import AsyncConnection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool
from sqlalchemy.engine import make_url

from app.ai.agent import create_chat_agent
from app.api.v1.routes import auth, chat, conversations, usage
from app.config import settings
from supabase import AsyncClient, AsyncClientOptions, acreate_client


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:

    async with HTTPXAsyncClient() as httpx_client:

        options = AsyncClientOptions(
            httpx_client=httpx_client
        )

        supabase_client: AsyncClient = await acreate_client(
            settings.supabase_url,
            settings.supabase_publishable_key.get_secret_value(),
            options=options,
        )

        app.state.supabase = supabase_client

        # Prepare a PostgreSQL connection URL for Psycopg.
        checkpoint_db_url = (
            make_url(settings.supabase_db_url.get_secret_value())
            .set(drivername="postgresql")
            .update_query_dict({"sslmode": "require"})
            .render_as_string(hide_password=False)
        )

        # Create the asynchronous PostgreSQL connection pool.
        checkpoint_pool: AsyncConnectionPool[AsyncConnection[DictRow]] = (
            AsyncConnectionPool(
                conninfo=checkpoint_db_url,
                min_size=1,
                max_size=5,
                timeout=30,
                kwargs={
                    "autocommit": True,
                    "prepare_threshold": 0,
                    "row_factory": dict_row,
                },
                open=False,
            )
        )

        try:
            # Start the connection pool.
            await checkpoint_pool.open(wait=True)

            # Initialize the LangGraph checkpointer.
            checkpointer = AsyncPostgresSaver(checkpoint_pool)

            # Create the required checkpoint tables and migrations.
            await checkpointer.setup()

            app.state.checkpointer = checkpointer

            # Create the agent with PostgreSQL persistence.
            app.state.chat_agent = create_chat_agent(checkpointer)

            yield

        finally:
            # Close the PostgreSQL connection pool.
            await checkpoint_pool.close()


app = FastAPI(
    title="Simple Chatbot",
    description="Simple chatbot with memory",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(usage.router)
app.include_router(conversations.router)