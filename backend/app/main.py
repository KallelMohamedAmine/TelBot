
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI
from app.config import settings
from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.sessions import router as sessions_router
from fastapi.middleware.cors import CORSMiddleware
from app.db import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="TelBot API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins = ["http://localhost:5173","http://localhost:8080"],
    allow_methods = ["*"],
    allow_headers = ["*"],
)


app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(sessions_router)
@app.get("/health")
async def health():
    checks = {"backend": "ok"}

    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            response = await client.get(f"{settings.QDRANT_URL}/")
            checks["qdrant"] = "ok" if response.status_code == 200 else "error"
        except httpx.HTTPError:
            checks["qdrant"] = "unreachable"

        try:
            response = await client.get(f"{settings.OLLAMA_URL}/api/tags")
            checks["ollama"] = "ok" if response.status_code == 200 else "error"
        except httpx.HTTPError:
            checks["ollama"] = "unreachable"

        try:
            response = await client.get(settings.FRONTEND_URL)
            checks["frontend"] = "ok" if response.status_code < 500 else "error"
        except httpx.HTTPError:
            checks["frontend"] = "unreachable"

    all_ok = all(value == "ok" for value in checks.values())
    return {
        "status": "ok" if all_ok else "degraded",
        "checks": checks,
        "models": {
            "chat": settings.CHAT_MODEL,
            "embed": settings.EMBED_MODEL,
        },
    }