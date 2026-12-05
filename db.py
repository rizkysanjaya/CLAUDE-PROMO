import sqlite3
from datetime import datetime
from config import DB_PATH

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS seen_alerts (
                id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT NOT NULL,
                discovered_at TEXT NOT NULL
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS seen_referral_links (
                link TEXT PRIMARY KEY,
                discovered_at TEXT NOT NULL
            );
        """)
        conn.commit()

def is_seen(alert_id: str) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("SELECT 1 FROM seen_alerts WHERE id = ?", (alert_id,))
        return cursor.fetchone() is not None

def mark_seen(alert_id: str, source: str, title: str, url: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO seen_alerts (id, source, title, url, discovered_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (alert_id, source, title, url, datetime.utcnow().isoformat())
        )
        conn.commit()

def is_referral_link_seen(link: str) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("SELECT 1 FROM seen_referral_links WHERE link = ?", (link,))
        return cursor.fetchone() is not None

def mark_referral_link_seen(link: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO seen_referral_links (link, discovered_at) VALUES (?, ?)",
            (link, datetime.utcnow().isoformat())
        )
        conn.commit()
