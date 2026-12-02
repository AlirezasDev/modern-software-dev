"""DevPulse v3 — Python stdlib WSGI + SQLite + Server-Side Rendered (SSR) HTML."""

from __future__ import annotations

import html
import os
import sqlite3
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode
from wsgiref.simple_server import make_server

APP_DIR = Path(__file__).resolve().parent
DEFAULT_DB = APP_DIR / "data" / "devpulse_v3.db"
VALID_PRIORITIES = {"low", "medium", "high"}


class TaskStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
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

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def stats(self) -> dict[str, int]:
        with self._connect() as conn:
            rows = conn.execute("SELECT status, COUNT(*) AS cnt FROM tasks GROUP BY status").fetchall()
        counts = {r["status"]: r["cnt"] for r in rows}
        return {
            "total": counts.get("open", 0) + counts.get("done", 0),
            "open": counts.get("open", 0),
            "done": counts.get("done", 0),
        }

    def list_tasks(self, q: str = "", status_filter: str = "") -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[str] = []
        if q.strip():
            pat = f"%{q.strip()}%"
            clauses.append("(title LIKE ? OR notes LIKE ?)")
            params.extend([pat, pat])
        if status_filter in {"open", "done"}:
            clauses.append("status = ?")
            params.append(status_filter)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT id, title, notes, priority, status, created_at FROM tasks {where} ORDER BY id DESC",  # noqa: S608
                params,
            ).fetchall()
        return [dict(r) for r in rows]

    def create(self, title: str, notes: str = "", priority: str = "medium") -> int:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("title must not be empty")
        prio = priority if priority in VALID_PRIORITIES else "medium"
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO tasks (title, notes, priority) VALUES (?, ?, ?)",
                (clean_title, notes.strip(), prio),
            )
            assert cur.lastrowid is not None
            return int(cur.lastrowid)

    def toggle(self, task_id: int) -> bool:
        with self._connect() as conn:
            row = conn.execute("SELECT status FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if not row:
                return False
            next_status = "open" if row["status"] == "done" else "done"
            conn.execute("UPDATE tasks SET status = ? WHERE id = ?", (next_status, task_id))
            return True

    def delete(self, task_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cur.rowcount > 0


def _render_page(tasks: list[dict[str, Any]], stats: dict[str, int], q: str, status_filter: str, error: str = "") -> str:
    err_html = f'<p style="color:#b91c1c;font-weight:600">{html.escape(error)}</p>' if error else ""
    items_html = []
    for t in tasks:
        title_style = ' style="text-decoration:line-through;color:#6b7280"' if t["status"] == "done" else ""
        toggle_label = "Reopen" if t["status"] == "done" else "Done"
        items_html.append(
            f"<li><div><strong{title_style}>{html.escape(t['title'])}</strong> "
            f"<span>[{html.escape(t['priority'])}]</span>"
            + (f"<div>{html.escape(t['notes'])}</div>" if t["notes"] else "")
            + f"</div><div>"
            f'<form method="post" action="/tasks/{t["id"]}/toggle" style="display:inline">'
            f'<button type="submit">{toggle_label}</button></form> '
            f'<form method="post" action="/tasks/{t["id"]}/delete" style="display:inline">'
            f'<button type="submit">Delete</button></form></div></li>'
        )
    list_markup = "\n".join(items_html) or "<li><em>No tasks yet.</em></li>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>DevPulse v3 — Python WSGI SSR</title>
<style>body{{font-family:system-ui,sans-serif;max-width:820px;margin:2rem auto;padding:0 1rem}}
li{{display:flex;justify-content:space-between;padding:.6rem 0;border-bottom:1px solid #e5e7eb}}</style>
</head><body>
<h1>DevPulse v3 <small>Python stdlib WSGI + SQLite SSR</small></h1>
<p>{stats['total']} total &middot; {stats['open']} open &middot; {stats['done']} done</p>
{err_html}
<form method="post" action="/tasks">
  <input name="title" placeholder="Task title..." required />
  <input name="notes" placeholder="Notes" />
  <select name="priority"><option value="low">Low</option><option value="medium" selected>Medium</option><option value="high">High</option></select>
  <button type="submit">Add Task</button>
</form>
<form method="get" action="/" style="margin-top:1rem">
  <input name="q" value="{html.escape(q)}" placeholder="Search..." />
  <select name="status">
    <option value="" {"selected" if not status_filter else ""}>All</option>
    <option value="open" {"selected" if status_filter == "open" else ""}>Open</option>
    <option value="done" {"selected" if status_filter == "done" else ""}>Done</option>
  </select>
  <button type="submit">Filter</button>
</form>
<ul style="list-style:none;padding:0">{list_markup}</ul>
</body></html>"""


def create_wsgi_app(db_path: Path | None = None) -> Callable[[dict[str, Any], Any], Iterable[bytes]]:
    store = TaskStore(db_path or Path(os.getenv("DEVPULSE_V3_DB", str(DEFAULT_DB))))

    def app(environ: dict[str, Any], start_response: Any) -> list[bytes]:
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = environ.get("PATH_INFO", "/")
        query = parse_qs(environ.get("QUERY_STRING", ""))

        if method == "GET" and path == "/":
            q = (query.get("q") or [""])[0]
            st = (query.get("status") or [""])[0]
            err = (query.get("error") or [""])[0]
            body = _render_page(store.list_tasks(q, st), store.stats(), q, st, err).encode("utf-8")
            start_response("200 OK", [("Content-Type", "text/html; charset=utf-8")])
            return [body]

        if method == "POST" and path == "/tasks":
            length = int(environ.get("CONTENT_LENGTH") or 0)
            raw = environ["wsgi.input"].read(length).decode("utf-8")
            form = parse_qs(raw)
            title = (form.get("title") or [""])[0]
            notes = (form.get("notes") or [""])[0]
            priority = (form.get("priority") or ["medium"])[0]
            try:
                store.create(title, notes, priority)
                start_response("303 See Other", [("Location", "/")])
                return [b""]
            except ValueError as exc:
                loc = "/?" + urlencode({"error": str(exc)})
                start_response("303 See Other", [("Location", loc)])
                return [b""]

        parts = [p for p in path.split("/") if p]
        if method == "POST" and len(parts) == 3 and parts[0] == "tasks" and parts[1].isdigit():
            task_id = int(parts[1])
            action = parts[2]
            ok = store.toggle(task_id) if action == "toggle" else store.delete(task_id) if action == "delete" else False
            if not ok:
                start_response("404 Not Found", [("Content-Type", "text/plain")])
                return [b"Task not found"]
            start_response("303 See Other", [("Location", "/")])
            return [b""]

        start_response("404 Not Found", [("Content-Type", "text/plain")])
        return [b"Not found"]

    return app


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8003"))
    print(f"DevPulse v3 WSGI SSR listening on http://127.0.0.1:{port}")
    make_server("127.0.0.1", port, create_wsgi_app()).serve_forever()
