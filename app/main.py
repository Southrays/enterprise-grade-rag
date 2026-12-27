from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from httpx import AsyncClient as HTTPXAsyncClient

from app.api.v1.routes import auth, chat, usage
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

        yield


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