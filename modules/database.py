import hashlib
import hmac
import json
import secrets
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

        connection.execute("""
            CREATE TABLE IF NOT EXISTS demo_session (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL DEFAULT '',
                logged_in INTEGER NOT NULL DEFAULT 0,
                is_demo INTEGER NOT NULL DEFAULT 0,
                dashboard_page TEXT NOT NULL DEFAULT 'Home',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        session_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(demo_session)"
            ).fetchall()
        }
        if "is_demo" not in session_columns:
            connection.execute(
                "ALTER TABLE demo_session ADD COLUMN is_demo INTEGER NOT NULL DEFAULT 0"
            )


def _hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    ).hex()
    return f"{salt}${digest}"


def _verify_password(password, stored_hash):
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    expected = _hash_password(password, salt)
    return hmac.compare_digest(expected, stored_hash)


def save_demo_session(name, email, password, logged_in=True, dashboard_page="Home"):
    """Persist the temporary demo account and active session state in SQLite."""
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO demo_session (
                id,
                name,
                email,
                password_hash,
                logged_in,
                is_demo,
                dashboard_page,
                updated_at
            )
            VALUES (1, ?, ?, ?, ?, 0, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                email = excluded.email,
                password_hash = excluded.password_hash,
                logged_in = excluded.logged_in,
                is_demo = 0,
                dashboard_page = excluded.dashboard_page,
                updated_at = CURRENT_TIMESTAMP
        """, (
            name.strip(),
            email.strip().lower(),
            _hash_password(password),
            int(bool(logged_in)),
            dashboard_page or "Home",
        ))


def start_demo_access(dashboard_page="Home"):
    """Activate direct demo access without overwriting any saved account."""
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO demo_session (
                id,
                name,
                email,
                password_hash,
                logged_in,
                is_demo,
                dashboard_page,
                updated_at
            )
            VALUES (1, 'Demo User', 'demo@clipquest.local', '', 1, 1, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                logged_in = 1,
                is_demo = 1,
                dashboard_page = excluded.dashboard_page,
                updated_at = CURRENT_TIMESTAMP
        """, (dashboard_page or "Home",))


def get_demo_session():
    """Load the persisted temporary demo session, if one exists."""
    with get_connection() as connection:
        row = connection.execute("""
            SELECT name, email, password_hash, logged_in, is_demo, dashboard_page
            FROM demo_session
            WHERE id = 1
        """).fetchone()
        return dict(row) if row else None


def verify_demo_credentials(email, password):
    """Validate sign-in credentials against the persisted temporary demo account."""
    saved = get_demo_session()
    if not saved:
        return None
    if email.strip().lower() != saved.get("email", ""):
        return None
    if not _verify_password(password, saved.get("password_hash", "")):
        return None
    return saved


def set_demo_session_logged_in(logged_in, dashboard_page=None, is_demo=None):
    """Update whether the persisted demo session is currently signed in."""
    with get_connection() as connection:
        updates = ["logged_in = ?", "updated_at = CURRENT_TIMESTAMP"]
        params = [int(bool(logged_in))]
        if dashboard_page is not None:
            updates.append("dashboard_page = ?")
            params.append(dashboard_page or "Home")
        if is_demo is not None:
            updates.append("is_demo = ?")
            params.append(int(bool(is_demo)))
        connection.execute(
            f"UPDATE demo_session SET {', '.join(updates)} WHERE id = 1",
            tuple(params),
        )


def update_demo_dashboard_page(dashboard_page):
    """Remember the active dashboard section across browser refreshes."""
    with get_connection() as connection:
        connection.execute("""
            UPDATE demo_session
            SET dashboard_page = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
        """, (dashboard_page or "Home",))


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