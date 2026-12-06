from pathlib import Path
import sqlite3
import uuid
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "database" / "sahulat.db"
SESSION_SPENDING_LIMIT_PKR = 10000.0
DEFAULT_WALLET_BALANCE_PKR = 10000.0


def init_wallet_table(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS wallet_transactions (
                tx_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                amount_pkr REAL NOT NULL,
                status TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


def process_simulated_payment(
    amount_pkr: float,
    confirmed: bool,
    session_id: str = "sess_default",
    current_balance_pkr: float = DEFAULT_WALLET_BALANCE_PKR,
    db_path: Path = DB_PATH,
) -> dict:
    init_wallet_table(db_path)
    tx_id = f"TX-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now(timezone.utc).isoformat()

    if amount_pkr <= 0:
        return {"approved": False, "tx_id": tx_id, "reason": "Payment amount must be greater than PKR 0."}

    if amount_pkr > SESSION_SPENDING_LIMIT_PKR:
        with sqlite3.connect(db_path) as conn:
            conn.execute(
                "INSERT INTO wallet_transactions VALUES (?, ?, ?, 'Rejected', 'Exceeds session spending limit', ?)",
                (tx_id, session_id, amount_pkr, now),
            )
            conn.commit()
        return {
            "approved": False,
            "tx_id": tx_id,
            "reason": f"Rejected: PKR {amount_pkr:,.0f} exceeds session spending limit of PKR {SESSION_SPENDING_LIMIT_PKR:,.0f}.",
            "remaining_balance_pkr": current_balance_pkr,
        }

    if amount_pkr > current_balance_pkr:
        return {
            "approved": False,
            "tx_id": tx_id,
            "reason": f"Rejected: Insufficient simulated balance (PKR {current_balance_pkr:,.0f} available).",
            "remaining_balance_pkr": current_balance_pkr,
        }

    if not confirmed:
        return {
            "approved": False,
            "tx_id": tx_id,
            "requires_confirmation": True,
            "amount_pkr": amount_pkr,
            "remaining_balance_pkr": current_balance_pkr,
            "reason": f"Awaiting explicit confirmation to charge PKR {amount_pkr:,.0f} (Balance after: PKR {current_balance_pkr - amount_pkr:,.0f}).",
        }

    new_balance = current_balance_pkr - amount_pkr
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO wallet_transactions VALUES (?, ?, ?, 'Approved', 'Confirmed simulated wallet charge', ?)",
            (tx_id, session_id, amount_pkr, now),
        )
        conn.commit()

    return {
        "approved": True,
        "tx_id": tx_id,
        "amount_pkr": amount_pkr,
        "remaining_balance_pkr": new_balance,
        "reason": f"Simulated payment of PKR {amount_pkr:,.0f} approved. Remaining balance: PKR {new_balance:,.0f}.",
    }