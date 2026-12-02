"""SQLite persistence and document-management helpers."""

import csv
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional


@contextmanager
def get_connection(database_path: Path | str) -> Iterator[sqlite3.Connection]:
    """Open a configured SQLite connection and close it after use."""
    connection = sqlite3.connect(str(database_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database(database_path: Path | str, sample_csv_path: Path | str) -> None:
    """Create the database schema and seed sample records on first creation."""
    database_file = Path(database_path)
    database_file.parent.mkdir(parents=True, exist_ok=True)
    should_seed = not database_file.exists()

    with get_connection(database_file) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS documents (
                document_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS search_history (
                search_id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL,
                searched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
                search_id INTEGER NOT NULL,
                document_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK (rating IN (-1, 1)),
                FOREIGN KEY (search_id) REFERENCES search_history(search_id) ON DELETE CASCADE,
                FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
            );
            """
        )
        connection.execute(
            "INSERT OR IGNORE INTO users (username) VALUES (?)",
            ("admin",),
        )
        if should_seed:
            seed_documents(connection, Path(sample_csv_path))


def seed_documents(connection: sqlite3.Connection, csv_path: Path) -> None:
    """Load initial sample documents from the packaged CSV file."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"Sample document file was not found: {csv_path}")
    with csv_path.open("r", encoding="utf-8-sig", newline="") as sample_file:
        reader = csv.DictReader(sample_file)
        required_columns = {"title", "category", "content"}
        if not required_columns.issubset(reader.fieldnames or set()):
            raise ValueError("Sample CSV must contain title, category, and content columns.")
        rows = [
            (row["title"], row["content"], row["category"])
            for row in reader
            if row.get("title") and row.get("content")
        ]
    connection.executemany(
        "INSERT INTO documents (title, content, category) VALUES (?, ?, ?)",
        rows,
    )


def get_documents(database_path: Path | str) -> list[dict]:
    with get_connection(database_path) as connection:
        rows = connection.execute(
            "SELECT document_id, title, content, category, created_at "
            "FROM documents ORDER BY document_id"
        ).fetchall()
    return [dict(row) for row in rows]


def get_document(database_path: Path | str, document_id: int) -> Optional[dict]:
    with get_connection(database_path) as connection:
        row = connection.execute(
            "SELECT document_id, title, content, category, created_at "
            "FROM documents WHERE document_id = ?",
            (document_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def add_document(
    database_path: Path | str,
    title: str,
    content: str,
    category: str = "General",
) -> int:
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO documents (title, content, category) VALUES (?, ?, ?)",
            (title, content, category),
        )
        return int(cursor.lastrowid)


def update_document(
    database_path: Path | str,
    document_id: int,
    title: str,
    content: str,
    category: str,
) -> bool:
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "UPDATE documents SET title = ?, content = ?, category = ? "
            "WHERE document_id = ?",
            (title, content, category, document_id),
        )
        return cursor.rowcount > 0


def delete_document(database_path: Path | str, document_id: int) -> bool:
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "DELETE FROM documents WHERE document_id = ?",
            (document_id,),
        )
        return cursor.rowcount > 0


def record_search(database_path: Path | str, query: str) -> int:
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO search_history (query) VALUES (?)",
            (query,),
        )
        return int(cursor.lastrowid)


def record_feedback(
    database_path: Path | str,
    search_id: int,
    document_id: int,
    rating: int,
) -> None:
    if rating not in (-1, 1):
        raise ValueError("Feedback rating must be 1 (helpful) or -1 (not helpful).")
    with get_connection(database_path) as connection:
        connection.execute(
            "INSERT INTO feedback (search_id, document_id, rating) VALUES (?, ?, ?)",
            (search_id, document_id, rating),
        )


def get_search_history(database_path: Path | str, limit: int = 100) -> list[dict]:
    if limit < 1:
        raise ValueError("History limit must be at least one.")
    with get_connection(database_path) as connection:
        rows = connection.execute(
            "SELECT search_id, query, searched_at FROM search_history "
            "ORDER BY searched_at DESC, search_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
