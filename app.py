import os
import sqlite3
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from agents.orchestrator import run_concierge_turn
from tools.availability import get_available_slots
from tools.booking import DB_PATH, init_db
from tools.provider_search import search_providers
from tools.tracer import record_event
from tools.wallet import init_wallet_table

load_dotenv()
init_db(DB_PATH)
init_wallet_table(DB_PATH)

st.set_page_config(
    page_title="Sahulat AI — Multi-Agent Service Concierge",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for executive hackathon polish
st.markdown("""
<style>
    .hero-card {
        background: linear-gradient(135deg, #064E3B 0%, #0F172A 65%, #1E293B 100%);
        border: 1px solid rgba(16, 185, 129, 0.35);
        border-radius: 16px;
        padding: 1.4rem 1.8rem;
        margin-bottom: 1.2rem;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.25);
    }
    .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        color: #ECFDF5;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .hero-sub {
        color: #A7F3D0;
        font-size: 0.98rem;
        margin-top: 0.35rem;
        margin-bottom: 0.85rem;
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .pill-badge {
        background: rgba(16, 185, 129, 0.16);
        border: 1px solid rgba(52, 211, 153, 0.45);
        color: #6EE7B7;
        padding: 0.22rem 0.7rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .confirm-box {
        background: rgba(245, 158, 11, 0.12);
        border: 1px solid rgba(245, 158, 11, 0.5);
        border-left: 5px solid #F59E0B;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin: 0.8rem 0;
    }
    .provider-card {
        background: #111C2E;
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)

if "session_id" not in st.session_state:
    st.session_state.session_id = "femhack_2026_session"
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Assalam-o-Alaikum! Welcome to **Sahulat AI** — your household service concierge.\n\n"
                "I coordinate **Home Services**, **Healthcare Appointments**, **Policy & Refund Guidance**, "
                "and **Confirmation-Gated Wallet Actions** in English and Roman Urdu."
            ),
        }
    ]
if "pending_action" not in st.session_state:
    st.session_state.pending_action = None
if "wallet_balance" not in st.session_state:
    st.session_state.wallet_balance = 10000.0


def get_db_counts() -> tuple[int, int]:
    with sqlite3.connect(DB_PATH) as conn:
        b_cnt = conn.execute("SELECT COUNT(*) FROM bookings WHERE status = 'Confirmed'").fetchone()[0]
        e_cnt = conn.execute("SELECT COUNT(*) FROM agent_events").fetchone()[0]
    return int(b_cnt), int(e_cnt)


def send_message(text: str) -> None:
    st.session_state.messages.append({"role": "user", "content": text})
    out = run_concierge_turn(
        user_message=text,
        session_id=st.session_state.session_id,
        customer_area=default_area,
        language=lang_choice,
        pending_action=st.session_state.pending_action,
        wallet_balance=st.session_state.wallet_balance,
    )
    st.session_state.pending_action = out.get("pending_action")
    st.session_state.wallet_balance = out.get("wallet_balance", st.session_state.wallet_balance)
    st.session_state.messages.append({"role": "assistant", "content": out["response"]})


# Sidebar Controls
with st.sidebar:
    st.markdown("## 🛠️ Sahulat AI")
    st.caption("FemHack 2026 · Multi-Agent Concierge")
    st.divider()

    lang_choice = st.radio(
        "Language / Zuban",
        options=["en", "ur"],
        format_func=lambda x: "🇬🇧 English" if x == "en" else "🇵🇰 Roman Urdu",
        horizontal=True,
    )
    default_area = st.text_input("Default Neighborhood", placeholder="e.g., Gulshan-e-Iqbal, DHA")

    st.divider()
    st.metric("Simulated Wallet (PKR)", f"{st.session_state.wallet_balance:,.0f}", delta="Session Cap: PKR 10,000")

    gemini_ready = bool(os.getenv("GEMINI_API_KEY"))
    if gemini_ready:
        st.success("Gemini Key Active · Tool-Grounded Mode")
    else:
        st.info("Deterministic Graph & Tool Mode")

    st.divider()
    st.markdown("**Try Demo Scenarios**")
    sample_prompts = [
        "I need an AC technician in Gulshan-e-Iqbal tomorrow. Also tell me your cancellation policy.",
        "I need a GP consultation in DHA tomorrow.",
        "What is the refund policy if a provider is 60 minutes late?",
        "Mujhe Gulshan-e-Iqbal mein electrician chahiye kal",
        "Pay PKR 15000 from my wallet",
    ]
    for sp in sample_prompts:
        if st.button(sp, use_container_width=True):
            st.session_state["_queued_prompt"] = sp

    st.divider()
    if st.button("Reset Chat History", use_container_width=True):
        st.session_state.messages = [st.session_state.messages[0]]
        st.session_state.pending_action = None
        st.rerun()

# Hero Header & Top KPI Strip
confirmed_count, trace_count = get_db_counts()

st.markdown("""
<div class="hero-card">
    <div class="hero-title">Sahulat AI — Everyday Household Concierge</div>
    <div class="hero-sub">Coordinated LangGraph Multi-Agent System for Home Services, Healthcare & Grounded Policy Support</div>
    <div class="badge-row">
        <span class="pill-badge">● 4-Agent LangGraph Router</span>
        <span class="pill-badge">● Real Dataset Grounding</span>
        <span class="pill-badge">● Human-in-the-Loop Confirmation</span>
        <span class="pill-badge">● SQLite Persistent Storage</span>
    </div>
</div>
""", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Active Agents", "4", "Orchestrator + 3 Specialists")
k2.metric("Confirmed Bookings", str(confirmed_count), "Persisted in SQLite")
k3.metric("Wallet Balance", f"PKR {st.session_state.wallet_balance:,.0f}", "Max PKR 10,000 / session")
k4.metric("Trace Events Logged", str(trace_count), "PII-Redacted Audit Trail")

st.write("")

tab_chat, tab_book, tab_bookings, tab_trace = st.tabs([
    "💬 1. Home / Concierge Chat",
    "🧰 2. Service Directory & Slots",
    "📅 3. My Bookings (SQLite)",
    "📡 4. Agent Monitoring & Traces",
])

with tab_chat:
    for m in st.session_state.messages:
        avatar = "🛠️" if m["role"] == "assistant" else "👤"
        with st.chat_message(m["role"], avatar=avatar):
            st.markdown(m["content"])

    pending = st.session_state.pending_action
    if pending:
        if pending.get("action_type") == "book_service":
            summary_html = (
                f"<strong>Action:</strong> Confirm Service Booking<br>"
                f"<strong>Service:</strong> {pending.get('service_name')} &nbsp;|&nbsp; "
                f"<strong>Provider:</strong> {pending.get('provider_name')} ({pending.get('provider_id')})<br>"
                f"<strong>When:</strong> {pending.get('date')} at {pending.get('slot')} &nbsp;|&nbsp; "
                f"<strong>Est. Range:</strong> {pending.get('price_range', 'Standard Rate')}"
            )
        else:
            summary_html = (
                f"<strong>Action:</strong> Simulated Wallet Payment<br>"
                f"<strong>Amount:</strong> PKR {float(pending.get('amount_pkr', 0)):,.0f}"
            )

        st.markdown(f'<div class="confirm-box">{summary_html}</div>', unsafe_allow_html=True)
        c1, c2, _ = st.columns([1.2, 1.2, 4])
        if c1.button("✅ Confirm Action", type="primary", use_container_width=True):
            send_message("Confirm")
            st.rerun()
        if c2.button("❌ Decline", use_container_width=True):
            send_message("Decline")
            st.rerun()

    queued = st.session_state.pop("_queued_prompt", None)
    prompt = st.chat_input("Ask in English or Roman Urdu (e.g., 'Book an electrician in Gulshan-e-Iqbal tomorrow')...") or queued
    if prompt:
        send_message(prompt)
        st.rerun()

with tab_book:
    st.subheader("Verified Provider & Slot Explorer")
    col_a, col_b, col_c = st.columns([2, 2, 1])
    svc_input = col_a.text_input("Service Keyword", value="ac")
    area_input = col_b.text_input("Neighborhood", value=default_area or "Gulshan-e-Iqbal")
    date_input = col_c.selectbox("Date", options=[f"2026-12-{d:02d}" for d in range(6, 13)], index=1)

    matches = search_providers(svc_input, area=area_input, limit=5)
    if not matches:
        st.info("No providers matched that filter in the dataset. Try 'electrician', 'ac', 'plumber', or 'gp'.")
    else:
        for p in matches:
            slots = get_available_slots(p["provider_id"], date_str=date_input) or get_available_slots(p["provider_id"])[:3]
            verified_badge = "✅ Verified" if p["verified"] else "Standard"
            st.markdown(f"""
            <div class="provider-card">
                <strong>{p['provider_name']}</strong> ({p['provider_id']}) &nbsp;·&nbsp; ⭐ {p['rating']}/5 &nbsp;·&nbsp; {verified_badge}<br>
                <span style="color:#94A3B8;font-size:0.88rem;">Areas: {p['areas_served']} &nbsp;|&nbsp; Available Slots ({date_input}): {', '.join(slots) if slots else 'Check availability'}</span>
            </div>
            """, unsafe_allow_html=True)

with tab_bookings:
    st.subheader("Persisted Bookings (Survives App Restart)")
    with sqlite3.connect(DB_PATH) as conn:
        bookings_df = pd.read_sql_query("SELECT * FROM bookings ORDER BY rowid DESC", conn)

    if bookings_df.empty:
        st.info("No bookings saved yet. Request a service in Concierge Chat and click Confirm Action.")
    else:
        st.dataframe(bookings_df, use_container_width=True, hide_index=True)
        active_ids = bookings_df[bookings_df["status"] == "Confirmed"]["booking_id"].tolist()
        if active_ids:
            st.divider()
            c_left, c_right = st.columns([3, 1])
            cancel_id = c_left.selectbox("Select Active Booking ID to Cancel", options=active_ids)
            if c_right.button("Cancel Booking", use_container_width=True):
                with sqlite3.connect(DB_PATH) as conn:
                    conn.execute("UPDATE bookings SET status = 'Cancelled' WHERE booking_id = ?", (cancel_id,))
                    conn.commit()
                record_event(st.session_state.session_id, "Booking Tool", "Tool", f"Cancelled booking {cancel_id}", 6)
                st.success(f"Booking {cancel_id} cancelled (Free >=2h prior; PKR 200 late fee rule applies to home services).")
                st.rerun()

with tab_trace:
    st.subheader("Real-Time Multi-Agent Execution Trace")
    with sqlite3.connect(DB_PATH) as conn:
        events_df = pd.read_sql_query(
            "SELECT timestamp, agent_name, event_type, details, duration_ms, status FROM agent_events ORDER BY rowid DESC LIMIT 50",
            conn,
        )
    if events_df.empty:
        st.info("No trace events logged yet.")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Traced Steps", len(events_df))
        m2.metric("Avg Step Latency", f"{events_df['duration_ms'].mean():.1f} ms")
        m3.metric("Success Rate", f"{(events_df['status'] == 'Success').mean() * 100:.0f}%")
        st.dataframe(events_df, use_container_width=True, hide_index=True)