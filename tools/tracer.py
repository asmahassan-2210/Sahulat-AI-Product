from datetime import datetime
from pathlib import Path
import re
import sqlite3
import uuid

DB_PATH = Path(__file__).resolve().parent.parent / "database" / "sahulat.db"
LOG_PATH = Path(__file__).resolve().parent.parent / "logs" / "app.log"

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_OR_ID_RE = re.compile(r"(?:\+?\d[\d\s\-]{7,}\d)")


def _sanitize_details(details: str) -> str:
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", details or "")
    cleaned = _PHONE_OR_ID_RE.sub("[REDACTED_NUMBER]", cleaned)
    safe_parts = [
        part.strip()
        for part in cleaned.split(" | ")
        if part.strip()
    ]
    return " | ".join(safe_parts)


def init_tracer_table(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_events (
                event_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                event_type TEXT NOT NULL,
                details TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                duration_ms INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Success'
            )
        """)
        conn.commit()


def record_event(
    session_id: str,
    agent_name: str,
    event_type: str,
    details: str,
    duration_ms: int = 10,
    status: str = "Success",
    db_path: Path = DB_PATH,
    log_path: Path = LOG_PATH,
) -> dict:
    init_tracer_table(db_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    event_id = f"EVT-{uuid.uuid4().hex[:8].upper()}"
    now_dt = datetime.now()
    ts_display = now_dt.strftime("%H:%M:%S")
    ts_full = now_dt.isoformat()
    safe_session = session_id or "anon_session"
    safe_details = _sanitize_details(details)
    safe_ms = max(0, int(duration_ms))

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO agent_events
            (event_id, session_id, agent_name, event_type, details, timestamp, duration_ms, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (event_id, safe_session, agent_name, event_type, safe_details, ts_full, safe_ms, status),
        )
        conn.commit()

    line = f"{ts_display} | {agent_name} | {event_type}: {safe_details} ({safe_ms}ms) [{status}]"
    with log_path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")

    return {
        "event_id": event_id,
        "session_id": safe_session,
        "time": ts_display,
        "agent": agent_name,
        "type": event_type,
        "details": safe_details,
        "duration_ms": safe_ms,
        "status": status,
        "formatted": line,
    }


def fetch_recent_events(limit: int = 50, db_path: Path = DB_PATH) -> list[dict]:
    init_tracer_table(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT event_id, session_id, agent_name, event_type, details, timestamp, duration_ms, status
            FROM agent_events
            ORDER BY rowid DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    return [dict(r) for r in rows]