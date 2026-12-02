"""FastAPI application entry point for the Week 2 Action Item Extractor.

Refactored in Exercise 3 to use FastAPI's ``lifespan`` lifecycle hook for
database initialization instead of side effects at import time.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .config import Settings
from .db import init_db
from .routers import action_items, notes

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite schema on application startup."""
    init_db()
    yield


settings = Settings.from_env()
app = FastAPI(title=settings.app_title, lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    html_path = FRONTEND_DIR / "index.html"
    return html_path.read_text(encoding="utf-8")


app.include_router(notes.router)
app.include_router(action_items.router)

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
