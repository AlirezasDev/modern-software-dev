from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .db import apply_seed_if_needed, engine
from .models import Base
from .routers import action_items as action_items_router
from .routers import notes as notes_router
from .routers import projects as projects_router

WEEK7_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = WEEK7_DIR / "data"
FRONTEND_DIR = WEEK7_DIR / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    apply_seed_if_needed()
    yield


app = FastAPI(title="Modern Software Dev Starter (Week 7)", version="0.2.0", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def root() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))


app.include_router(notes_router.router)
app.include_router(action_items_router.router)
app.include_router(projects_router.router)
