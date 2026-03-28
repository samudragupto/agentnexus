from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from app.core.database import database
from app.core.redis_client import redis_client
from app.api.routes.health import router as health_router
from app.api.routes.tokens import router as tokens_router
from app.api.routes.agents import router as agents_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.connect()
    await redis_client.connect()
    yield
    await database.disconnect()
    await redis_client.disconnect()


app = FastAPI(
    title="AgentNexus API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api", tags=["health"])
app.include_router(tokens_router, prefix="/api/tokens", tags=["tokens"])
app.include_router(agents_router, prefix="/api/agents", tags=["agents"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)