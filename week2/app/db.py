"""SQLite database access layer for notes and action items.

Refactored in Exercise 3 for safe connection lifecycle management, foreign key
enforcement, configurable database path, and explicit not-found signaling.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .config import DEFAULT_DATA_DIR, DEFAULT_DB_PATH

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = DEFAULT_DATA_DIR
DB_PATH = DEFAULT_DB_PATH


def ensure_data_directory_exists(db_path: Path | None = None) -> None:
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a SQLite connection and ensuring clean closure."""
    target = db_path or DB_PATH
    ensure_data_directory_exists(target)
    connection = sqlite3.connect(target)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db(db_path: Path | None = None) -> None:
    """Initialize database tables if they do not already exist."""
    with get_connection(db_path) as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS action_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_id INTEGER,
                text TEXT NOT NULL,
                done INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE SET NULL
            );
            """
        )


def insert_note(content: str, db_path: Path | None = None) -> int:
    with get_connection(db_path) as connection:
        cursor = connection.cursor()
        cursor.execute("INSERT INTO notes (content) VALUES (?)", (content,))
        assert cursor.lastrowid is not None
        return int(cursor.lastrowid)


def list_notes(db_path: Path | None = None) -> list[sqlite3.Row]:
    with get_connection(db_path) as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT id, content, created_at FROM notes ORDER BY id DESC")
        return list(cursor.fetchall())


def get_note(note_id: int, db_path: Path | None = None) -> sqlite3.Row | None:
    with get_connection(db_path) as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, content, created_at FROM notes WHERE id = ?",
            (note_id,),
        )
        return cursor.fetchone()


def insert_action_items(
    items: list[str],
    note_id: int | None = None,
    db_path: Path | None = None,
) -> list[int]:
    if not items:
        return []
    with get_connection(db_path) as connection:
        cursor = connection.cursor()
        ids: list[int] = []
        for item in items:
            cursor.execute(
                "INSERT INTO action_items (note_id, text) VALUES (?, ?)",
                (note_id, item),
            )
            assert cursor.lastrowid is not None
            ids.append(int(cursor.lastrowid))
        return ids


def list_action_items(
    note_id: int | None = None,
    db_path: Path | None = None,
) -> list[sqlite3.Row]:
    with get_connection(db_path) as connection:
        cursor = connection.cursor()
        if note_id is None:
            cursor.execute(
                "SELECT id, note_id, text, done, created_at FROM action_items ORDER BY id DESC"
            )
        else:
            cursor.execute(
                "SELECT id, note_id, text, done, created_at "
                "FROM action_items WHERE note_id = ? ORDER BY id DESC",
                (note_id,),
            )
        return list(cursor.fetchall())


def mark_action_item_done(
    action_item_id: int,
    done: bool,
    db_path: Path | None = None,
) -> bool:
    """Update an action item's done flag. Returns True if a row was updated."""
    with get_connection(db_path) as connection:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE action_items SET done = ? WHERE id = ?",
            (1 if done else 0, action_item_id),
        )
        return cursor.rowcount > 0
