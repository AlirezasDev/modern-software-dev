"""DevPulse v1 — FastAPI + SQLite + Vanilla JS full-stack application."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
DB_PATH = Path(os.getenv("DEVPULSE_V1_DB", str(APP_DIR / "data" / "devpulse.db")))

Priority = Literal["low", "medium", "high"]
TaskStatus = Literal["open", "done"]


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    notes: str = Field(default="", max_length=2000)
    priority: Priority = "medium"

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be empty")
        return cleaned


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    notes: str | None = Field(default=None, max_length=2000)
    priority: Priority | None = None
    status: TaskStatus | None = None

    @field_validator("title")
    @classmethod
    def clean_optional_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be empty")
        return cleaned


class TaskRead(BaseModel):
    id: int
    title: str
    notes: str
    priority: Priority
    status: TaskStatus
    created_at: str


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT DEFAULT (datetime('now'))
            )
            """
        )


def _row_to_task(row: sqlite3.Row) -> TaskRead:
    return TaskRead(
        id=row["id"],
        title=row["title"],
        notes=row["notes"],
        priority=row["priority"],
        status=row["status"],
        created_at=row["created_at"],
    )


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title="DevPulse v1 (FastAPI + SQLite)", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/stats")
def get_stats() -> dict[str, int]:
    with get_conn() as conn:
        rows = conn.execute("SELECT status, COUNT(*) AS cnt FROM tasks GROUP BY status").fetchall()
    counts = {r["status"]: r["cnt"] for r in rows}
    open_cnt = counts.get("open", 0)
    done_cnt = counts.get("done", 0)
    return {"total": open_cnt + done_cnt, "open": open_cnt, "done": done_cnt}


@app.get("/api/tasks", response_model=list[TaskRead])
def list_tasks(
    q: str | None = None,
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    priority: Priority | None = None,
) -> list[TaskRead]:
    clauses: list[str] = []
    params: list[str] = []
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        clauses.append("(title LIKE ? OR notes LIKE ?)")
        params.extend([pattern, pattern])
    if status_filter:
        clauses.append("status = ?")
        params.append(status_filter)
    if priority:
        clauses.append("priority = ?")
        params.append(priority)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT id, title, notes, priority, status, created_at FROM tasks {where_sql} ORDER BY id DESC",  # noqa: S608
            params,
        ).fetchall()
    return [_row_to_task(r) for r in rows]


@app.post("/api/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate) -> TaskRead:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, notes, priority) VALUES (?, ?, ?)",
            (payload.title, payload.notes.strip(), payload.priority),
        )
        row = conn.execute(
            "SELECT id, title, notes, priority, status, created_at FROM tasks WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    return _row_to_task(row)


@app.put("/api/tasks/{task_id}", response_model=TaskRead)
def update_task(task_id: int, payload: TaskUpdate) -> TaskRead:
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id, title, notes, priority, status, created_at FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        new_title = payload.title if payload.title is not None else existing["title"]
        new_notes = payload.notes.strip() if payload.notes is not None else existing["notes"]
        new_priority = payload.priority if payload.priority is not None else existing["priority"]
        new_status = payload.status if payload.status is not None else existing["status"]
        conn.execute(
            "UPDATE tasks SET title = ?, notes = ?, priority = ?, status = ? WHERE id = ?",
            (new_title, new_notes, new_priority, new_status, task_id),
        )
        updated = conn.execute(
            "SELECT id, title, notes, priority, status, created_at FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
    return _row_to_task(updated)


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int) -> Response:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
