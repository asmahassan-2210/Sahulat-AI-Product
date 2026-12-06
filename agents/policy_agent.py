from tools.policy_retrieval import retrieve_policy

URGENT_SAFETY_TERMS = [
    "electric shock", "sparking", "fire", "gas leak", "bleeding",
    "chest pain", "emergency", "unconscious", "harassment", "threat", "unsafe",
]


def run_policy_agent(message: str, lang: str = "en") -> dict:
    low = message.lower()

    if any(term in low for term in URGENT_SAFETY_TERMS):
        escalated = (
            "Urgent safety concern detected. Escalating immediately to **Sahulat Human Safety & Support Desk** "
            "(Priority Ticket #SAF-911). If there is immediate physical danger or medical emergency, call local emergency services right away."
        )
        return {
            "reply": escalated,
            "escalated": True,
            "tool_trace": ["Policy & Support Agent | Urgent Safety Escalation Triggered"],
        }

    policy_excerpt = retrieve_policy(message)
    summary_lines = []

    if any(k in low for k in ["cancel", "cancellation"]):
        summary_lines.append(
            "- **Cancellation:** Free cancellation up to **2 hours** before a booking. A **PKR 200** late fee applies to home services; **no late cancellation fee** applies to health or education bookings."
        )
    if any(k in low for k in ["refund", "no-show", "no show", "incomplete", "money back", "wapis"]):
        summary_lines.append(
            "- **Refunds:** **Full refund** if a provider does not arrive within **60 minutes** of the slot; **up to 50% partial refund** for incomplete work after support review within **48 hours**."
        )
    if any(k in low for k in ["payment", "fail", "deduct", "wallet", "charge", "limit"]):
        summary_lines.append(
            "- **Payments:** Failed deductions are reversed within **24 hours**. Simulated wallet actions require explicit confirmation and respect the **PKR 10,000** session cap."
        )

    if not summary_lines:
        summary_lines.append(policy_excerpt[:900])

    header = "Sahulat Policy & Support Guidance:\n" if lang != "ur" else "Sahulat Policy aur Support Maloomat:\n"
    return {
        "reply": header + "\n".join(summary_lines),
        "escalated": False,
        "tool_trace": ["Policy & Support Agent | Policy FAQ Retrieved"],
    }