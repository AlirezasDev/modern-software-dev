import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .db import apply_seed_if_needed, engine
from .models import Base
from .routers import action_items as action_items_router
from .routers import notes as notes_router

WEEK6_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = WEEK6_DIR / "data"
FRONTEND_DIR = WEEK6_DIR / "frontend"

DEFAULT_ALLOWED_ORIGINS = ["http://localhost:8000", "http://127.0.0.1:8000"]


def _get_allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "")
    parsed = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return parsed or DEFAULT_ALLOWED_ORIGINS


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    apply_seed_if_needed()
    yield


app = FastAPI(title="Modern Software Dev Starter (Week 6)", version="0.1.0", lifespan=lifespan)

# Mount static frontend
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

# Restricted CORS policy: explicit origins, methods, and headers (no wildcard + credentials)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/")
async def root() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))


# Routers
app.include_router(notes_router.router)
app.include_router(action_items_router.router)
