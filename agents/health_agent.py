from agents.home_agent import KNOWN_AREAS
from tools.availability import get_available_slots
from tools.provider_search import search_providers

HEALTH_KEYWORDS = [
    "doctor", "gp", "general physician", "dentist", "dental",
    "lab", "test", "physiotherapy", "physio", "clinic", "health", "checkup",
]


def run_health_agent(message: str, area: str = "", lang: str = "en") -> dict:
    low = message.lower()
    specialty = "gp consultation"
    for kw in HEALTH_KEYWORDS:
        if kw in low:
            specialty = kw
            break

    found_area = area
    for a in KNOWN_AREAS:
        if a in low:
            found_area = a.title()
            break

    target_date = "2026-12-07" if ("tomorrow" in low or "kal" in low) else "2026-12-06"

    if not found_area:
        msg = (
            "Health appointment ke liye aap kis area ka clinic ya doctor chahte hain?"
            if lang == "ur"
            else "Which area do you prefer for your health appointment (e.g., DHA, Clifton, Gulshan-e-Iqbal)?"
        )
        return {
            "reply": msg,
            "providers": [],
            "pending_action": None,
            "tool_trace": ["Health Agent | Missing Area -> Prompted User"],
        }

    providers = search_providers(specialty, area=found_area, limit=3)
    if not providers:
        providers = search_providers("doctor", area=found_area, limit=3) or search_providers("health", area=None, limit=2)

    if not providers:
        return {
            "reply": f"No health specialists found for '{specialty}' in {found_area} in the current dataset.",
            "providers": [],
            "pending_action": None,
            "tool_trace": ["Health Agent | No Matching Provider"],
        }

    top = providers[0]
    slots = get_available_slots(top["provider_id"], date_str=target_date)
    chosen_slot = slots[0] if slots else "11:30 AM"

    lines = []
    for i, p in enumerate(providers, start=1):
        p_slots = get_available_slots(p["provider_id"], date_str=target_date)
        slot_txt = ", ".join(p_slots) if p_slots else chosen_slot
        lines.append(f"{i}. **{p['provider_name']}** ({p['provider_id']}) — {p['rating']}/5 | Slots: {slot_txt}")

    pending = {
        "action_type": "book_service",
        "domain": "health",
        "customer_id": "CUST-001",
        "provider_id": top["provider_id"],
        "provider_name": top["provider_name"],
        "service_id": top.get("service_id") or "SVC-HLTH",
        "service_name": specialty.title(),
        "date": target_date,
        "slot": chosen_slot,
        "price_range": "PKR 1,500–3,000",
    }

    reply = (
        f"Available **{specialty}** options in **{found_area}** ({target_date}):\n"
        + "\n".join(lines)
        + f"\n\nConfirm booking with **{top['provider_name']}** at **{chosen_slot}**?"
    )

    return {
        "reply": reply,
        "providers": providers,
        "pending_action": pending,
        "tool_trace": [
            f"Health Agent | Provider Search ({specialty}, {found_area}) -> {len(providers)} matches",
            f"Health Agent | Slot Check ({top['provider_id']}) -> {chosen_slot}",
        ],
    }