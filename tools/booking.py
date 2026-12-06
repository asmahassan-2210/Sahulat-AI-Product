from pathlib import Path
import sqlite3
import uuid

DB_PATH = Path(__file__).resolve().parent.parent / "database" / "sahulat.db"


def init_db(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                booking_id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                service_id TEXT NOT NULL,
                date TEXT NOT NULL,
                slot TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Confirmed'
            )
        """)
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


def create_confirmed_booking(
    confirmed: bool,
    customer_id: str,
    provider_id: str,
    service_id: str,
    date_str: str,
    slot: str,
    db_path: Path = DB_PATH,
) -> dict:
    if not confirmed:
        return {"created": False, "reason": "Explicit user confirmation required before booking."}

    init_db(db_path)
    booking_id = f"BKG-{uuid.uuid4().hex[:8].upper()}"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO bookings (booking_id, customer_id, provider_id, service_id, date, slot, status)
            VALUES (?, ?, ?, ?, ?, ?, 'Confirmed')
            """,
            (booking_id, customer_id, provider_id, service_id, date_str, slot),
        )
        conn.commit()

    return {
        "created": True,
        "booking_id": booking_id,
        "customer_id": customer_id,
        "provider_id": provider_id,
        "service_id": service_id,
        "date": date_str,
        "slot": slot,
        "status": "Confirmed",
    }