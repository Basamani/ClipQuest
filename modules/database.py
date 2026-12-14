import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "clipquest.db"


@contextmanager
def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA synchronous=NORMAL")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with get_connection() as connection:
        connection.execute("PRAGMA journal_mode=WAL")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS media (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                language TEXT,
                transcript TEXT,
                chapters TEXT,
                segments TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(media)"
            ).fetchall()
        }

        required_columns = {
            "language": "TEXT",
            "transcript": "TEXT",
            "chapters": "TEXT",
            "segments": "TEXT",
            "created_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        }

        for column, column_type in required_columns.items():
            if column not in columns:
                connection.execute(
                    f"ALTER TABLE media ADD COLUMN {column} {column_type}"
                )


def _to_json(value):
    if value is None:
        return "[]"

    if isinstance(value, str):
        return value

    return json.dumps(value, ensure_ascii=False)


def _slim_segments(segments):
    if not isinstance(segments, list):
        return []

    result = []

    for segment in segments:
        if not isinstance(segment, dict):
            continue

        result.append({
            "start": segment.get("start", 0),
            "end": segment.get("end", 0),
            "text": segment.get("text", ""),
        })

    return result


def save_media(
    name,
    file_path,
    language,
    transcript,
    chapters,
    segments,
):
    slim_segments = _slim_segments(segments)

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO media (
                name,
                file_path,
                language,
                transcript,
                chapters,
                segments
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            name,
            file_path,
            language,
            transcript,
            _to_json(chapters),
            _to_json(slim_segments),
        ))

        return cursor.lastrowid


def get_media_list():
    """Load lightweight media information for the library screen."""

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                id,
                name,
                file_path,
                language,
                chapters,
                created_at
            FROM media
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_media_by_id(media_id):
    """Load full content only when a specific media item is needed."""

    with get_connection() as connection:
        row = connection.execute("""
            SELECT
                id,
                name,
                file_path,
                language,
                transcript,
                chapters,
                segments,
                created_at
            FROM media
            WHERE id = ?
        """, (media_id,)).fetchone()

        return dict(row) if row else None


def get_all_media():
    """Compatibility function for existing code."""

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                id,
                name,
                file_path,
                language,
                transcript,
                chapters,
                segments,
                created_at
            FROM media
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def delete_media(media_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM media WHERE id = ?",
            (media_id,),
        )