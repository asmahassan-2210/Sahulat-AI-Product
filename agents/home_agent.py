from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

from tools.availability import get_available_slots
from tools.provider_search import search_providers

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"

KNOWN_AREAS = [
    "gulshan-e-iqbal", "gulshan", "dha", "clifton", "pechs", "johar",
    "gulistan-e-jauhar", "north nazimabad", "nazimabad", "shah faisal",
    "malir", "korangi", "saddar", "bahadurabad", "tariq road", "karsaz",
]

HOME_KEYWORDS = [
    "electrician", "ac", "air conditioner", "plumber", "plumbing",
    "cleaner", "cleaning", "carpenter", "painter", "pest", "handyman",
    "bijli", "safai", "mistri", "plumber",
]


def extract_home_details(message: str, default_area: str = "") -> dict:
    low = message.lower()
    service = "home service"
    for kw in HOME_KEYWORDS:
        if kw in low:
            service = "ac technician" if kw in ("ac", "air conditioner") else kw
            break

    found_area = default_area
    for area in KNOWN_AREAS:
        if area in low:
            found_area = area.title()
            break

    # Default window anchored to dataset range (2026-12-06 to 2026-12-12) or relative day
    target_date = "2026-12-07"
    if "today" in low or "aaj" in low:
        target_date = "2026-12-06"
    elif "tomorrow" in low or "kal" in low:
        target_date = "2026-12-07"
    else:
        for i in range(6, 13):
            day_str = f"2026-12-{i:02d}"
            if day_str in low:
                target_date = day_str
                break

    return {"service": service, "area": found_area, "date": target_date}


def get_price_range(service_name: str) -> tuple[str, str]:
    svc_path = DATA_DIR / "services.csv"
    if not svc_path.exists():
        return ("SVC-HOME", "PKR 1,000–3,500")
    df = pd.read_csv(svc_path)
    low = service_name.lower()
    matches = df[df["service_name"].astype(str).str.lower().str.contains(low, na=False)]
    if matches.empty:
        return ("SVC-HOME", "PKR 1,000–3,500")
    row = matches.iloc[0]
    svc_id = str(row.get("service_id", "SVC-HOME"))
    min_p = row.get("min_price", row.get("price_min", ""))
    max_p = row.get("max_price", row.get("price_max", ""))
    base_p = row.get("base_price", row.get("price", ""))
    if pd.notna(min_p) and pd.notna(max_p):
        price_str = f"PKR {min_p}–{max_p}"
    elif pd.notna(base_p):
        price_str = f"PKR {base_p}"
    else:
        price_str = "PKR 1,000–3,500"
    return (svc_id, price_str)


def run_home_agent(message: str, area: str = "", lang: str = "en") -> dict:
    details = extract_home_details(message, default_area=area)
    service = details["service"]
    target_area = details["area"]
    target_date = details["date"]

    if not target_area:
        msg = (
            "Aap kis area/ilaaqay mein service chahte hain (maslan Gulshan-e-Iqbal ya DHA)?"
            if lang == "ur"
            else "Which area or neighborhood do you need this home service in (for example, Gulshan-e-Iqbal or DHA)?"
        )
        return {
            "reply": msg,
            "providers": [],
            "pending_action": None,
            "tool_trace": ["Home Agent | Missing Area -> Prompted User"],
        }

    providers = search_providers(service, area=target_area, limit=3)
    service_id, price_range = get_price_range(service)

    enriched = []
    for p in providers:
        slots = get_available_slots(p["provider_id"], date_str=target_date)
        if not slots:
            slots = get_available_slots(p["provider_id"], date_str=None)[:2]
        enriched.append({**p, "slots": slots, "service_id": service_id, "price_range": price_range})

    if not enriched:
        fallback_providers = search_providers(service, area=None, limit=2)
        alt_lines = [
            f"- {fp['provider_name']} (Rating {fp['rating']}/5, Areas: {fp['areas_served']})"
            for fp in fallback_providers
        ]
        alt_text = "\n".join(alt_lines) if alt_lines else "No matching providers found in dataset."
        return {
            "reply": f"No direct {service} match in {target_area} for {target_date}. Nearest alternatives:\n{alt_text}",
            "providers": [],
            "pending_action": None,
            "tool_trace": ["Home Agent | Provider Search -> No Direct Area Match"],
        }

    top = enriched[0]
    chosen_slot = top["slots"][0] if top["slots"] else "10:00 AM"

    lines = []
    for idx, item in enumerate(enriched, start=1):
        v_tag = "Verified" if item["verified"] else "Unverified"
        slot_txt = ", ".join(item["slots"]) if item["slots"] else "Check schedule"
        lines.append(
            f"{idx}. **{item['provider_name']}** ({item['provider_id']}) — {item['rating']}/5 ({v_tag}) | "
            f"Slots ({target_date}): {slot_txt} | Est: {item['price_range']}"
        )

    pending = {
        "action_type": "book_service",
        "domain": "home",
        "customer_id": "CUST-001",
        "provider_id": top["provider_id"],
        "provider_name": top["provider_name"],
        "service_id": service_id,
        "service_name": service.title(),
        "date": target_date,
        "slot": chosen_slot,
        "price_range": price_range,
    }

    if lang == "ur":
        reply = (
            f"Mujhe {target_area} ke liye {service} providers mile hain:\n"
            + "\n".join(lines)
            + f"\n\nKya aap **{top['provider_name']}** ke saath **{target_date}** ko **{chosen_slot}** slot confirm karna chahte hain? (Haan/Confirm likhein ya button dabayein)"
        )
    else:
        reply = (
            f"I found {len(enriched)} matching **{service}** option(s) for **{target_area}** ({target_date}):\n"
            + "\n".join(lines)
            + f"\n\nWould you like me to book **{top['provider_name']}** on **{target_date}** at **{chosen_slot}** ({price_range})? Please confirm before I create the booking."
        )

    return {
        "reply": reply,
        "providers": enriched,
        "pending_action": pending,
        "tool_trace": [
            f"Home Agent | Provider Search ({service}, {target_area}) -> {len(enriched)} matches",
            f"Home Agent | Availability Checked ({top['provider_id']}, {target_date})",
        ],
    }