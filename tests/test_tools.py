import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
    
from pathlib import Path
from tools.booking import create_confirmed_booking, init_db
from tools.policy_retrieval import retrieve_policy
from tools.wallet import process_simulated_payment


def test_booking_requires_confirmation(tmp_path: Path):
    db = tmp_path / "test.db"
    init_db(db)
    unconfirmed = create_confirmed_booking(False, "C1", "P1", "S1", "2026-12-07", "10:00 AM", db_path=db)
    assert unconfirmed["created"] is False

    confirmed = create_confirmed_booking(True, "C1", "P1", "S1", "2026-12-07", "10:00 AM", db_path=db)
    assert confirmed["created"] is True
    assert confirmed["booking_id"].startswith("BKG-")


def test_wallet_cap_and_confirmation(tmp_path: Path):
    db = tmp_path / "wallet.db"
    over_cap = process_simulated_payment(15000, True, session_id="t1", db_path=db)
    assert over_cap["approved"] is False

    unconf = process_simulated_payment(2000, False, session_id="t1", db_path=db)
    assert unconf["approved"] is False
    assert unconf.get("requires_confirmation") is True

    ok = process_simulated_payment(2000, True, session_id="t1", db_path=db)
    assert ok["approved"] is True
    assert ok["remaining_balance_pkr"] == 8000.0


def test_policy_retrieval_non_empty():
    txt = retrieve_policy("cancellation fee and refund")
    assert isinstance(txt, str) and len(txt) > 10