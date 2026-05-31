"""
modules/m7_frontend/page_order.py
====================================
Page 3 — Order Medicine (AI Agent)
Version: with st.dialog popup + blurred background simulator.
Quantity removed from wholesaler simulator.
"""

import time
import sqlite3
import os
import streamlit as st
from modules.m7_frontend.config import api_get, api_post, format_inr


def render():
    st.header("🤖 Order Medicine — AI Agent")
    st.caption("The AI agent contacts wholesalers and waits for the first reply")

    if "order_medicine_input" not in st.session_state:
        st.session_state["order_medicine_input"] = ""

    col1, col2 = st.columns([4, 1])
    with col1:
        medicine_name = st.text_input(
            "Medicine Name",
            value=st.session_state["order_medicine_input"],
            placeholder="e.g. Azithral 500 Tablet",
        )
        st.session_state["order_medicine_input"] = medicine_name

    with col2:
        if "order_quantity" not in st.session_state:
            st.session_state["order_quantity"] = 5
        quantity = st.number_input(
            "Quantity", min_value=1,
            value=st.session_state["order_quantity"],
        )
        st.session_state["order_quantity"] = quantity

    if not medicine_name.strip():
        st.info("Type a medicine name above to begin.")
        st.session_state.pop("wholesaler_data", None)
        st.session_state.pop("wholesaler_medicine", None)
        return

    # ── Find Wholesalers ──────────────────────────────────────
    if st.button("🏪 Find Wholesalers", use_container_width=False):
        with st.spinner("Looking up wholesalers..."):
            data = api_get("/api/wholesalers/for-medicine",
                           params={"name": medicine_name})
        if data:
            st.session_state["wholesaler_data"]     = data
            st.session_state["wholesaler_medicine"] = medicine_name

    if (
        "wholesaler_data" in st.session_state
        and st.session_state.get("wholesaler_medicine", "") == medicine_name
    ):
        wdata = st.session_state["wholesaler_data"]
        mfr   = wdata.get("manufacturer", "Unknown")
        wlist = wdata.get("wholesalers", [])

        st.info(
            f"🏭 Manufacturer: **{mfr}** · "
            f"{wdata.get('total_wholesalers', 0)} wholesaler(s) found"
        )
        if wlist:
            for w in wlist:
                wc1, wc2 = st.columns([5, 2])
                with wc1:
                    st.markdown(f"**{w['name']}**")
                    st.caption(
                        f"📍 {w.get('address', '')}  |  "
                        f"📱 {w.get('whatsapp_number', '')}"
                    )
                with wc2:
                    st.caption(f"Companies: {len(w.get('companies', []))}")
        else:
            st.warning(
                f"No wholesalers found for **{mfr}**. "
                "Add them via Order History → Wholesaler Management."
            )

    st.divider()

    # ── Start AI Ordering ─────────────────────────────────────
    if st.button("🚀 Start AI Ordering", use_container_width=True, type="primary"):
        with st.spinner("Starting AI agent..."):
            result = api_post("/api/agent/order", json={
                "medicine_name": medicine_name,
                "quantity":      quantity,
            })
        if result:
            session_id = result.get("session_id", "")
            st.session_state["active_session_id"]    = session_id
            st.session_state["active_medicine_name"] = medicine_name
            st.session_state["active_quantity"]      = quantity
            st.session_state["show_simulator"]       = False
            time.sleep(1)
            st.rerun()

    if "active_session_id" not in st.session_state:
        return

    session_id  = st.session_state["active_session_id"]
    session_med = st.session_state.get("active_medicine_name", medicine_name)
    session_qty = st.session_state.get("active_quantity", quantity)

    status_data = api_get(f"/api/agent/status/{session_id}")

    if not status_data:
        with st.spinner("Starting agent..."):
            time.sleep(3)
        st.rerun()
        return

    status        = status_data.get("status", "pending")
    requests_sent = status_data.get("wholesalers_contacted", 0)
    polls         = status_data.get("poll_attempts", 0)

    # ── LOADER ────────────────────────────────────────────────
    if status in ("pending", "requests_sent", "reply_received"):
        st.divider()

        loader_msg = {
            "pending":        f"🔍 Checking your stock for **{session_med}**...",
            "requests_sent":  f"📤 Requests sent to {requests_sent} wholesaler(s). Waiting for reply...",
            "reply_received": "📩 Reply received! Parsing with AI...",
        }.get(status, "Processing...")

        st.markdown(
            f"""
            <div style="
                border: 1px solid #444;
                border-radius: 12px;
                padding: 28px 24px;
                text-align: center;
                margin-bottom: 16px;
            ">
                <div style="font-size:36px;margin-bottom:12px;">⏳</div>
                <div style="font-size:16px;font-weight:600;margin-bottom:8px;">
                    AI Agent is working...
                </div>
                <div style="font-size:14px;color:gray;margin-bottom:8px;">
                    {loader_msg}
                </div>
                <div style="font-size:12px;color:gray;">
                    Poll #{polls} · Session: <code>{session_id}</code>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if status == "requests_sent" and requests_sent > 0:
            if st.button(
                "📱 Reply as Wholesaler",
                use_container_width=True,
                type="secondary",
            ):
                st.session_state["show_simulator"] = True
                st.rerun()

        if st.session_state.get("show_simulator"):
            _simulator_dialog(session_id, session_med, session_qty)

        st.caption("🔄 Auto-refreshing every 5 seconds...")
        time.sleep(5)
        st.rerun()
        return

    # ── TERMINAL STATES ───────────────────────────────────────
    st.divider()

    if status == "in_stock":
        st.success(
            f"✅ **{session_med}** is already in your stock "
            f"({status_data.get('stock_quantity', 0)} units). No order needed."
        )

    elif status == "no_wholesalers":
        st.error(
            f"❌ No wholesalers found for **{status_data.get('manufacturer', '')}**. "
            "Add them via Order History → Wholesaler Management."
        )

    elif status == "timed_out":
        st.error(
            "⏰ No reply within 10 minutes. "
            "Try again or contact the wholesaler directly."
        )

    elif status == "order_ready":
        winner_name  = status_data.get("winner_wholesaler_name", "")
        winner_price = status_data.get("winner_price", 0.0)
        winner_req   = status_data.get("winner_order_request_id", 0)

        st.success(
            f"🎯 **Reply received from {winner_name}** "
            f"at {format_inr(winner_price)}/unit"
        )
        st.metric("Total Amount", format_inr(winner_price * session_qty))

        if st.button(
            "✅ Confirm Order & Generate PDF",
            use_container_width=True,
            type="primary",
        ):
            with st.spinner("Confirming order and generating PDF..."):
                confirm = api_post(
                    f"/api/orders/confirm/{winner_req}", json={}
                )
            if confirm:
                order_id = confirm.get("order_id")
                st.success(f"✅ Order #{order_id} confirmed with {winner_name}!")
                st.info(f"Total: {format_inr(confirm.get('total_amount', 0))}")
                st.markdown(
                    f"📄 **[Download Purchase Order PDF]"
                    f"(http://localhost:8000"
                    f"/api/orders/download-pdf/{order_id})**"
                )
                for k in [
                    "active_session_id", "active_medicine_name",
                    "active_quantity", "wholesaler_data",
                    "wholesaler_medicine", "show_simulator",
                ]:
                    st.session_state.pop(k, None)

    elif status == "error":
        st.error(
            f"⚠️ Error: {status_data.get('error_message', 'Unknown error')}"
        )

    st.divider()
    if st.button("🔄 Start New Order"):
        for k in [
            "active_session_id", "active_medicine_name",
            "active_quantity", "wholesaler_data",
            "wholesaler_medicine", "order_medicine_input",
            "order_quantity", "show_simulator",
        ]:
            st.session_state.pop(k, None)
        st.rerun()


# ─────────────────────────────────────────────────────────────
# SIMULATOR — st.dialog popup with blurred background
# ─────────────────────────────────────────────────────────────

@st.dialog("📱 Wholesaler Reply")
def _simulator_dialog(session_id: str, session_med: str, retailer_qty: int):
    st.markdown(
        f"The retailer has requested **{retailer_qty} units** of "
        f"**{session_med}**. Reply as the wholesaler below."
    )
    st.divider()

    wholesalers_data = api_get("/api/wholesalers/all")
    wholesaler_list  = (
        wholesalers_data.get("wholesalers", []) if wholesalers_data else []
    )
    order_req_id = _get_order_request_id(session_id)

    if wholesaler_list:
        w_names  = {w["name"]: w["id"] for w in wholesaler_list}
        sel_w    = st.selectbox("Wholesaler replying", list(w_names.keys()))
        sel_w_id = w_names[sel_w]
    else:
        sel_w_id = 1
        st.warning("No wholesalers found — using ID 1")

    st.divider()

    sim_avail      = st.radio(
        "Is the medicine available?",
        ["Yes ✅", "No ❌"],
        horizontal=True,
    )
    available_bool = "Yes" in sim_avail

    if available_bool:
        sim_price = st.number_input(
            "Price per unit (₹)",
            min_value=0.0,
            value=85.0,
            step=0.5,
        )
        default_msg = (
            f"haan bhai, {session_med} available hai. "
            f"{retailer_qty} strip de sakte hain. "
            f"{int(sim_price)} rupaye per strip."
        )
    else:
        sim_price   = 0.0
        default_msg = f"nahi bhai, {session_med} abhi stock mein nahi hai."

    sim_msg = st.text_area(
        "Reply message",
        value=default_msg,
        height=80,
    )

    st.divider()

    if st.button("📤 Send Reply", use_container_width=True, type="primary"):
        reply_result = api_post(
            "/api/simulator/wholesaler-reply",
            json={
                "wholesaler_id":    sel_w_id,
                "order_request_id": order_req_id,
                "medicine_name":    session_med,
                "available":        available_bool,
                "quantity":         retailer_qty,
                "price":            sim_price,
                "message":          sim_msg,
            },
        )
        if reply_result:
            st.session_state["show_simulator"] = False
            st.success("✅ Reply sent!")
            time.sleep(1)
            st.rerun()
        else:
            st.error("Failed to send reply. Is the API server running?")


def _get_order_request_id(session_id: str) -> int:
    db_path = os.getenv("DATABASE_PATH", "database/inventory.db")
    try:
        conn = sqlite3.connect(db_path)
        cur  = conn.cursor()
        cur.execute(
            "SELECT id FROM order_requests WHERE session_id=? "
            "ORDER BY id ASC LIMIT 1",
            (session_id,),
        )
        row = cur.fetchone()
        conn.close()
        return row[0] if row else 0
    except Exception:
        return 0
