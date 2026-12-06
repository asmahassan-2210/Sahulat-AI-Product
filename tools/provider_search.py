from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"
if not DATA_DIR.exists():
    DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def search_providers(service_name: str, area: str | None = None, limit: int = 3) -> list[dict]:
    providers_df = pd.read_csv(DATA_DIR / "providers.csv")
    services_df = pd.read_csv(DATA_DIR / "services.csv")

    raw_q = (service_name or "").strip().lower()
    tokens = [t for t in raw_q.replace("-", " ").split() if t not in {"technician", "service", "services", "consultation", "appointment"}]
    if not tokens and raw_q:
        tokens = [raw_q]

    mask = pd.Series(False, index=services_df.index)
    for tok in tokens:
        mask = mask | services_df["service_name"].astype(str).str.lower().str.contains(tok, regex=False, na=False)
        if "category" in services_df.columns:
            mask = mask | services_df["category"].astype(str).str.lower().str.contains(tok, regex=False, na=False)

    matched_services = services_df[mask]
    service_ids = set(matched_services["service_id"].astype(str)) if not matched_services.empty else set()

    df = providers_df.copy()
    if service_ids and "service_id" in df.columns:
        df = df[df["service_id"].astype(str).isin(service_ids)]
    elif "category" in df.columns:
        cat_mask = pd.Series(False, index=df.index)
        for tok in tokens:
            cat_mask = cat_mask | df["category"].astype(str).str.lower().str.contains(tok, regex=False, na=False)
        df = df[cat_mask]

    if area and "areas_served" in df.columns:
        area_q = area.strip().lower()
        area_filtered = df[df["areas_served"].astype(str).str.lower().str.contains(area_q, regex=False, na=False)]
        if not area_filtered.empty:
            df = area_filtered

    if df.empty:
        return []

    if "verified" in df.columns:
        df["_verified_rank"] = df["verified"].astype(str).str.lower().isin(["true", "1", "yes", "verified"]).astype(int)
    else:
        df["_verified_rank"] = 0

    rating_col = "rating_avg" if "rating_avg" in df.columns else ("rating" if "rating" in df.columns else None)
    df["_rating_val"] = pd.to_numeric(df[rating_col], errors="coerce").fillna(0.0) if rating_col else 0.0

    df = df.sort_values(by=["_verified_rank", "_rating_val"], ascending=[False, False]).head(limit)

    results = []
    for _, row in df.iterrows():
        results.append({
            "provider_id": str(row.get("provider_id", "")),
            "provider_name": str(row.get("provider_name", row.get("name", "Provider"))),
            "rating": float(row["_rating_val"]),
            "verified": bool(row["_verified_rank"]),
            "areas_served": str(row.get("areas_served", "")),
            "service_id": str(row.get("service_id", "")),
        })
    return results