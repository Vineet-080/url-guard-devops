"""SQLite/PostgreSQL database setup and ORM-free lightweight repository for URL Guard."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "url_guard.db"


def get_db_path() -> Path:
    raw = os.getenv("URL_GUARD_DB_PATH", str(DEFAULT_DB_PATH))
    path = Path(raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(get_db_path()), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS url_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern TEXT UNIQUE NOT NULL,
                action TEXT NOT NULL CHECK(action IN ('allow', 'block')),
                reason TEXT NOT NULL,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                prediction TEXT NOT NULL,
                confidence REAL NOT NULL,
                source TEXT NOT NULL DEFAULT 'api',
                scanned_by TEXT NOT NULL DEFAULT 'anonymous',
                created_at TEXT NOT NULL
            )
            """
        )


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_user(username: str, password_hash: str, role: str = "user") -> Dict[str, Any]:
    now = utc_now_iso()
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, now),
        )
        return {"id": cur.lastrowid, "username": username, "role": role, "created_at": now}


def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None


def list_rules() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM url_rules ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


def get_matching_rule(url: str) -> Optional[Dict[str, Any]]:
    lower_url = url.lower()
    for rule in list_rules():
        if rule["pattern"].lower() in lower_url:
            return rule
    return None


def create_rule(pattern: str, action: str, reason: str, created_by: str) -> Dict[str, Any]:
    now = utc_now_iso()
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO url_rules (pattern, action, reason, created_by, created_at) VALUES (?, ?, ?, ?, ?)",
            (pattern, action, reason, created_by, now),
        )
        return {
            "id": cur.lastrowid,
            "pattern": pattern,
            "action": action,
            "reason": reason,
            "created_by": created_by,
            "created_at": now,
        }


def update_rule(rule_id: int, action: str, reason: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE url_rules SET action = ?, reason = ? WHERE id = ?",
            (action, reason, rule_id),
        )
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM url_rules WHERE id = ?", (rule_id,)).fetchone()
        return dict(row) if row else None


def delete_rule(rule_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM url_rules WHERE id = ?", (rule_id,))
        return cur.rowcount > 0


def record_scan(url: str, prediction: str, confidence: float, source: str, scanned_by: str) -> Dict[str, Any]:
    now = utc_now_iso()
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO scan_history (url, prediction, confidence, source, scanned_by, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (url, prediction, confidence, source, scanned_by, now),
        )
        return {
            "id": cur.lastrowid,
            "url": url,
            "prediction": prediction,
            "confidence": confidence,
            "source": source,
            "scanned_by": scanned_by,
            "created_at": now,
        }


def list_scans(limit: int = 50) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM scan_history ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def delete_scan(scan_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM scan_history WHERE id = ?", (scan_id,))
        return cur.rowcount > 0
