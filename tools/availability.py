from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"


def get_available_slots(provider_id: str, date_str: str | None = None) -> list[str]:
    avail_df = pd.read_csv(DATA_DIR / "provider_availability.csv")
    df = avail_df[avail_df["provider_id"].astype(str) == str(provider_id)].copy()

    if "is_available" in df.columns:
        df = df[df["is_available"].astype(str).str.lower().isin(["true", "1", "yes", "available"])]
    elif "status" in df.columns:
        df = df[~df["status"].astype(str).str.lower().isin(["booked", "unavailable", "cancelled"])]

    if date_str and "date" in df.columns:
        df = df[df["date"].astype(str).str.strip() == date_str.strip()]

    slot_col = "slot" if "slot" in df.columns else ("time_slot" if "time_slot" in df.columns else None)
    if not slot_col or df.empty:
        return []

    slots = sorted(df[slot_col].dropna().astype(str).unique().tolist())
    return slots