from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.rag_router import router
from rag.generate import RagPipeline


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.rag = RagPipeline()
    yield
    app.state.rag = None

app = FastAPI(title="TP7 - RAG local", lifespan=lifespan)
app.include_router(router)
