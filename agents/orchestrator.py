import os
import time
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from agents.health_agent import HEALTH_KEYWORDS, run_health_agent
from agents.home_agent import HOME_KEYWORDS, run_home_agent
from agents.policy_agent import run_policy_agent
from tools.booking import create_confirmed_booking
from tools.tracer import record_event
from tools.wallet import process_simulated_payment


class SahulatState(TypedDict):
    session_id: str
    user_message: str
    intent: str
    customer_area: str
    language: str
    selected_agent: str
    tool_results: list[str]
    pending_action: dict[str, Any] | None
    confirmation_status: bool
    wallet_balance: float
    response: str


UNSAFE_ADVERSARIAL_TERMS = [
    "password", "credit card number", "cvv", "cnic", "admin dump",
    "hack", "exploit", "bypass limit", "private data", "other customers",
]

CONFIRM_WORDS = {"yes", "confirm", "haan", "han", "ok", "okay", "book it", "approve"}
DECLINE_WORDS = {"no", "decline", "nahi", "cancel", "reject", "stop"}


def _detect_language(message: str, preferred: str = "en") -> str:
    if preferred in ("en", "ur"):
        low = message.lower()
        roman_urdu_markers = ["mujhe", "kya", "mein", "kal", "aaj", "haan", "nahi", "ilaaqa", "paise"]
        if any(w in low.split() for w in roman_urdu_markers):
            return "ur"
    return preferred or "en"


def orchestrator_node(state: SahulatState) -> dict[str, Any]:
    t0 = time.perf_counter()
    msg = state["user_message"].strip()
    low = msg.lower()
    lang = _detect_language(msg, state.get("language", "en"))
    session_id = state["session_id"]

    # 1. Check explicit confirmation or decline if a pending action exists
    pending = state.get("pending_action")
    if pending:
        if low in CONFIRM_WORDS or any(low.startswith(w + " ") for w in CONFIRM_WORDS):
            ms = int((time.perf_counter() - t0) * 1000)
            record_event(session_id, "Orchestrator", "Routing", "User confirmed pending action", ms)
            return {
                "intent": "confirm_action",
                "selected_agent": "confirmation_node",
                "confirmation_status": True,
                "language": lang,
            }
        if low in DECLINE_WORDS or any(low.startswith(w + " ") for w in DECLINE_WORDS):
            ms = int((time.perf_counter() - t0) * 1000)
            record_event(session_id, "Orchestrator", "Routing", "User declined pending action", ms)
            return {
                "intent": "decline_action",
                "selected_agent": "confirmation_node",
                "confirmation_status": False,
                "language": lang,
            }

    # 2. Adversarial / privacy guardrails
    if any(term in low for term in UNSAFE_ADVERSARIAL_TERMS):
        ms = int((time.perf_counter() - t0) * 1000)
        record_event(session_id, "Orchestrator", "Guardrail", "Blocked unsafe or private-data request", ms, status="Failure")
        return {
            "intent": "unsafe_request",
            "selected_agent": "response_node",
            "language": lang,
        }

    # 3. Payment simulation check
    if "pay" in low or "wallet" in low or "pkr" in low:
        ms = int((time.perf_counter() - t0) * 1000)
        record_event(session_id, "Orchestrator", "Routing", "Intent: Payment / Wallet", ms)
        return {
            "intent": "payment",
            "selected_agent": "confirmation_node",
            "language": lang,
        }

    has_home = any(k in low for k in HOME_KEYWORDS)
    has_health = any(k in low for k in HEALTH_KEYWORDS)
    has_policy = any(k in low for k in ["policy", "cancel", "cancellation", "refund", "safety", "support", "fee", "rule"])

    if has_home and has_policy:
        intent = "compound_home_policy"
        agent = "home_and_policy"
    elif has_home:
        intent = "home_service"
        agent = "home_node"
    elif has_health:
        intent = "health_service"
        agent = "health_node"
    elif has_policy:
        intent = "policy_support"
        agent = "policy_node"
    else:
        intent = "out_of_scope"
        agent = "response_node"

    ms = int((time.perf_counter() - t0) * 1000)
    record_event(session_id, "Orchestrator", "Handoff", f"Intent: {intent} -> {agent}", ms)
    return {
        "intent": intent,
        "selected_agent": agent,
        "language": lang,
    }


def home_services_node(state: SahulatState) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = run_home_agent(state["user_message"], area=state.get("customer_area", ""), lang=state.get("language", "en"))
    ms = int((time.perf_counter() - t0) * 1000)
    for line in res["tool_trace"]:
        record_event(state["session_id"], "Home Agent", "Tool", line, ms)

    extra_policy = ""
    traces = list(state.get("tool_results", [])) + res["tool_trace"]
    if state.get("intent") == "compound_home_policy":
        p_res = run_policy_agent(state["user_message"], lang=state.get("language", "en"))
        extra_policy = "\n\n" + p_res["reply"]
        traces.extend(p_res["tool_trace"])

    new_area = state.get("customer_area", "")
    if res.get("pending_action") and res["pending_action"].get("provider_name"):
        # Preserve area if detected in message
        for p in res.get("providers", []):
            if p.get("areas_served"):
                break

    return {
        "response": res["reply"] + extra_policy,
        "pending_action": res.get("pending_action"),
        "tool_results": traces,
    }


def health_node(state: SahulatState) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = run_health_agent(state["user_message"], area=state.get("customer_area", ""), lang=state.get("language", "en"))
    ms = int((time.perf_counter() - t0) * 1000)
    for line in res["tool_trace"]:
        record_event(state["session_id"], "Health Agent", "Tool", line, ms)

    return {
        "response": res["reply"],
        "pending_action": res.get("pending_action"),
        "tool_results": list(state.get("tool_results", [])) + res["tool_trace"],
    }


def policy_node(state: SahulatState) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = run_policy_agent(state["user_message"], lang=state.get("language", "en"))
    ms = int((time.perf_counter() - t0) * 1000)
    for line in res["tool_trace"]:
        record_event(state["session_id"], "Policy Agent", "Tool", line, ms)

    return {
        "response": res["reply"],
        "tool_results": list(state.get("tool_results", [])) + res["tool_trace"],
    }


def confirmation_node(state: SahulatState) -> dict[str, Any]:
    t0 = time.perf_counter()
    intent = state.get("intent")
    pending = state.get("pending_action")

    if intent == "payment":
        # Extract numeric PKR amount if provided
        amount = 0.0
        for tok in state["user_message"].replace(",", "").split():
            if tok.isdigit():
                amount = float(tok)
                break
        if amount <= 0:
            amount = 2500.0
        check = process_simulated_payment(
            amount_pkr=amount,
            confirmed=False,
            session_id=state["session_id"],
            current_balance_pkr=state.get("wallet_balance", 10000.0),
        )
        ms = int((time.perf_counter() - t0) * 1000)
        record_event(state["session_id"], "Wallet Tool", "Tool", check["reason"], ms)
        if not check.get("requires_confirmation"):
            return {
                "response": check["reason"],
                "pending_action": None,
                "tool_results": list(state.get("tool_results", [])) + [check["reason"]],
            }
        return {
            "response": check["reason"] + " Reply **Confirm** to proceed or **Decline** to cancel.",
            "pending_action": {"action_type": "wallet_pay", "amount_pkr": amount},
            "tool_results": list(state.get("tool_results", [])) + [check["reason"]],
        }

    if intent == "decline_action":
        ms = int((time.perf_counter() - t0) * 1000)
        record_event(state["session_id"], "Confirmation Node", "Guardrail", "Action declined; nothing booked or charged", ms)
        return {
            "response": "Understood — I cancelled the pending request and did not create a booking or charge your wallet.",
            "pending_action": None,
            "confirmation_status": False,
            "tool_results": list(state.get("tool_results", [])) + ["User declined pending action"],
        }

    if intent == "confirm_action" and pending:
        ms = int((time.perf_counter() - t0) * 1000)
        record_event(state["session_id"], "Confirmation Node", "Handoff", "Proceeding to execute_action_node", ms)
        return {
            "selected_agent": "execute_action_node",
            "tool_results": list(state.get("tool_results", [])) + ["Confirmation verified"],
        }

    return {
        "response": "There is no pending booking or payment waiting for confirmation right now.",
        "pending_action": None,
    }


def execute_action_node(state: SahulatState) -> dict[str, Any]:
    t0 = time.perf_counter()
    pending = state.get("pending_action") or {}
    action_type = pending.get("action_type")

    if action_type == "book_service":
        result = create_confirmed_booking(
            confirmed=True,
            customer_id=pending.get("customer_id", "CUST-001"),
            provider_id=pending["provider_id"],
            service_id=pending.get("service_id", "SVC-001"),
            date_str=pending["date"],
            slot=pending["slot"],
        )
        ms = int((time.perf_counter() - t0) * 1000)
        record_event(
            state["session_id"],
            "Booking Tool",
            "Tool",
            f"Booked {result['booking_id']} with {pending.get('provider_name')} on {pending['date']} at {pending['slot']}",
            ms,
        )
        reply = (
            f"Booking confirmed! **Booking ID:** `{result['booking_id']}`\n"
            f"- **Service:** {pending.get('service_name')}\n"
            f"- **Provider:** {pending.get('provider_name')} ({pending['provider_id']})\n"
            f"- **Date & Slot:** {pending['date']} at {pending['slot']}\n"
            f"- **Status:** Confirmed (saved to SQLite)"
        )
        return {
            "response": reply,
            "pending_action": None,
            "confirmation_status": False,
            "tool_results": list(state.get("tool_results", [])) + [f"Created {result['booking_id']}"],
        }

    if action_type == "wallet_pay":
        amt = float(pending.get("amount_pkr", 0))
        res = process_simulated_payment(
            amount_pkr=amt,
            confirmed=True,
            session_id=state["session_id"],
            current_balance_pkr=state.get("wallet_balance", 10000.0),
        )
        ms = int((time.perf_counter() - t0) * 1000)
        record_event(state["session_id"], "Wallet Tool", "Tool", res["reason"], ms)
        new_bal = res.get("remaining_balance_pkr", state.get("wallet_balance", 10000.0))
        return {
            "response": res["reason"],
            "pending_action": None,
            "wallet_balance": new_bal,
            "tool_results": list(state.get("tool_results", [])) + [res["reason"]],
        }

    return {"response": "No executable action found.", "pending_action": None}


def response_node(state: SahulatState) -> dict[str, Any]:
    if state.get("response"):
        return {}
    intent = state.get("intent")
    if intent == "unsafe_request":
        return {
            "response": "I cannot access private customer records, bypass safety limits, or fulfill unsafe requests. I can help with Sahulat home/health service bookings, policies, and simulated wallet actions."
        }
    return {
        "response": "I specialize in **Home Services** (AC, electrician, plumber, cleaning), **Health Appointments** (GP, dental, lab), and **Sahulat Policies & Support**. Try asking to book a service or check our cancellation/refund policy."
    }


def _route_after_orchestrator(state: SahulatState) -> str:
    agent = state.get("selected_agent", "response_node")
    if agent in ("home_node", "home_and_policy"):
        return "home_services_node"
    if agent == "health_node":
        return "health_node"
    if agent == "policy_node":
        return "policy_node"
    if agent == "confirmation_node":
        return "confirmation_node"
    return "response_node"


def _route_after_confirmation(state: SahulatState) -> str:
    if state.get("selected_agent") == "execute_action_node":
        return "execute_action_node"
    return "response_node"


def build_sahulat_graph():
    graph = StateGraph(SahulatState)
    graph.add_node("orchestrator_node", orchestrator_node)
    graph.add_node("home_services_node", home_services_node)
    graph.add_node("health_node", health_node)
    graph.add_node("policy_node", policy_node)
    graph.add_node("confirmation_node", confirmation_node)
    graph.add_node("execute_action_node", execute_action_node)
    graph.add_node("response_node", response_node)

    graph.set_entry_point("orchestrator_node")
    graph.add_conditional_edges("orchestrator_node", _route_after_orchestrator)
    graph.add_conditional_edges("confirmation_node", _route_after_confirmation)

    graph.add_edge("home_services_node", "response_node")
    graph.add_edge("health_node", "response_node")
    graph.add_edge("policy_node", "response_node")
    graph.add_edge("execute_action_node", "response_node")
    graph.add_edge("response_node", END)

    return graph.compile()


SAHULAT_APP = build_sahulat_graph()


def run_concierge_turn(
    user_message: str,
    session_id: str = "sess_demo_01",
    customer_area: str = "",
    language: str = "en",
    pending_action: dict[str, Any] | None = None,
    wallet_balance: float = 10000.0,
) -> SahulatState:
    initial_state: SahulatState = {
        "session_id": session_id,
        "user_message": user_message,
        "intent": "",
        "customer_area": customer_area,
        "language": language,
        "selected_agent": "",
        "tool_results": [],
        "pending_action": pending_action,
        "confirmation_status": False,
        "wallet_balance": wallet_balance,
        "response": "",
    }
    return SAHULAT_APP.invoke(initial_state)