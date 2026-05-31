"""
modules/m7_frontend/page_order.py
====================================
Page 3 — Order Medicine (AI Agent)
Fixed: no navigation resets, medicine name fully persists.
"""

import time
import sqlite3
import os
import streamlit as st
from modules.m7_frontend.config import api_get, api_post, status_badge, format_inr


def render():
    st.header("🤖 Order Medicine — AI Agent")
    st.caption("The AI agent contacts wholesalers and waits for the first reply")

    # ── Medicine name — persists in session state ─────────────
    # Initialise if missing
    if "order_medicine_input" not in st.session_state:
        st.session_state["order_medicine_input"] = ""

    col1, col2 = st.columns([4, 1])
    with col1:
        medicine_name = st.text_input(
            "Medicine Name",
            value=st.session_state["order_medicine_input"],
            placeholder="e.g. Azithral 500 Tablet",
        )
        # Keep session state in sync with typing
        st.session_state["order_medicine_input"] = medicine_name

    with col2:
        if "order_quantity" not in st.session_state:
            st.session_state["order_quantity"] = 5
        quantity = st.number_input(
            "Quantity", min_value=1,
            value=st.session_state["order_quantity"]
        )
        st.session_state["order_quantity"] = quantity

    if not medicine_name.strip():
        st.info("Type a medicine name above to begin.")
        st.session_state.pop("wholesaler_data", None)
        st.session_state.pop("wholesaler_medicine", None)
        return

    # ── Find Wholesalers button ───────────────────────────────
    if st.button("🏪 Find Wholesalers", use_container_width=False):
        with st.spinner("Looking up wholesalers..."):
            data = api_get("/api/wholesalers/for-medicine",
                           params={"name": medicine_name})
        if data:
            st.session_state["wholesaler_data"]     = data
            st.session_state["wholesaler_medicine"] = medicine_name

    # Show wholesaler results (only if matching current medicine)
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
                "Add them via Page 5 → Wholesaler Management tab."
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
            st.success(f"✅ Agent started! Session: `{session_id}`")
            time.sleep(1)
            st.rerun()

    # ── Live Status Tracker ───────────────────────────────────
    if "active_session_id" not in st.session_state:
        return

    session_id  = st.session_state["active_session_id"]
    session_med = st.session_state.get("active_medicine_name", medicine_name)
    session_qty = st.session_state.get("active_quantity", quantity)

    st.subheader(f"📡 Live Status — {session_med}")

    status_data = api_get(f"/api/agent/status/{session_id}")

    if not status_data:
        st.warning("Waiting for agent to register...")
        time.sleep(3)
        st.rerun()
        return

    status        = status_data.get("status", "pending")
    step_message  = status_data.get("step_message", "")
    requests_sent = status_data.get("wholesalers_contacted", 0)
    polls         = status_data.get("poll_attempts", 0)

    # ── Step tracker ──────────────────────────────────────────
    steps = [
        "1. Check your stock",
        "2. Find wholesalers (M1 + M3)",
        "3. Send order requests",
        "4. Wait for wholesaler reply",
        "5. Parse reply with Gemini AI",
        "6. Flag first responder",
    ]
    done_map = {
        "in_stock": 1, "no_wholesalers": 2,
        "requests_sent": 3, "reply_received": 5,
        "order_ready": 6, "timed_out": 4, "error": 0,
    }
    done_up_to = done_map.get(status, 0)

    for idx, label in enumerate(steps, 1):
        if idx < done_up_to:
            st.success(f"✅ {label}")
        elif idx == done_up_to:
            if status in ("timed_out", "no_wholesalers", "error"):
                st.error(f"❌ {label}")
            else:
                st.success(f"✅ {label}")
        elif (idx == done_up_to + 1 and
              status not in ("order_ready", "in_stock", "no_wholesalers", "timed_out")):
            st.info(f"⏳ {label}  ← current")
        else:
            st.caption(f"⬜ {label}")

    st.divider()
    st.markdown(f"**Status:** {status_badge(status)}")
    st.info(step_message)

    if requests_sent > 0:
        st.caption(
            f"📤 {requests_sent} wholesaler(s) contacted · "
            f"🔄 {polls} poll(s)"
        )

    # ── SIMULATOR PANEL ───────────────────────────────────────
    if status in ("requests_sent", "reply_received", "pending") and requests_sent > 0:
        st.divider()
        st.subheader("📱 Wholesaler Reply Simulator")
        st.warning(
            "⬇️ The agent is **waiting for a wholesaler reply**. "
            "**YOU play the wholesaler** — fill the form and click Send Reply."
        )

        wholesalers_data = api_get("/api/wholesalers/all")
        wholesaler_list  = (wholesalers_data.get("wholesalers", [])
                            if wholesalers_data else [])
        order_req_id     = _get_order_request_id(session_id)

        st.caption(
            f"Session: `{session_id}` · "
            f"Order Request ID: `{order_req_id}`"
        )

        sim_col1, sim_col2 = st.columns(2)
        with sim_col1:
            if wholesaler_list:
                w_names  = {w["name"]: w["id"] for w in wholesaler_list}
                sel_w    = st.selectbox("Wholesaler replying", list(w_names.keys()))
                sel_w_id = w_names[sel_w]
            else:
                sel_w_id = 1
                st.warning("No wholesalers — using ID 1")

            sim_avail      = st.radio("Available?", ["Yes ✅", "No ❌"], horizontal=True)
            available_bool = "Yes" in sim_avail

        with sim_col2:
            sim_qty   = st.number_input("Quantity", min_value=0, value=10)
            sim_price = st.number_input("Price/unit (₹)", min_value=0.0,
                                        value=85.0, step=0.5)

        sim_msg = st.text_area(
            "Reply message",
            value=(
                f"haan bhai, {session_med} available hai. "
                f"{sim_qty} strip de sakte hain. "
                f"{int(sim_price)} rupaye per strip."
            ),
            height=80,
        )

        if st.button("📤 Send Reply as Wholesaler",
                     use_container_width=True, type="primary"):
            reply_result = api_post(
                "/api/simulator/wholesaler-reply",
                json={
                    "wholesaler_id":    sel_w_id,
                    "order_request_id": order_req_id,
                    "medicine_name":    session_med,
                    "available":        available_bool,
                    "quantity":         sim_qty,
                    "price":            sim_price,
                    "message":          sim_msg,
                },
            )
            if reply_result:
                st.success("✅ Reply sent! Agent detects within 10 seconds...")
                time.sleep(2)
                st.rerun()
            else:
                st.error("Reply failed — is the API server running?")

    # ── ORDER READY ───────────────────────────────────────────
    if status == "order_ready":
        st.divider()
        winner_name  = status_data.get("winner_wholesaler_name", "")
        winner_price = status_data.get("winner_price", 0.0)
        winner_req   = status_data.get("winner_order_request_id", 0)

        st.success(f"🎯 **Winner: {winner_name}** at {format_inr(winner_price)}/unit")
        st.metric("Total Amount", format_inr(winner_price * session_qty))

        if st.button("✅ Confirm Order & Generate PDF",
                     use_container_width=True, type="primary"):
            with st.spinner("Generating PDF..."):
                confirm = api_post(f"/api/orders/confirm/{winner_req}", json={})
            if confirm:
                order_id = confirm.get("order_id")
                st.success(f"✅ Order #{order_id} confirmed with {winner_name}!")
                st.info(f"Total: {format_inr(confirm.get('total_amount', 0))}")
                pdf_url = (
                    f"http://localhost:8000/api/orders/download-pdf/{order_id}"
                )
                st.markdown(f"📄 **[Download Purchase Order PDF]({pdf_url})**")
                for k in ["active_session_id", "active_medicine_name",
                          "active_quantity", "wholesaler_data",
                          "wholesaler_medicine"]:
                    st.session_state.pop(k, None)

    # ── Reset button ──────────────────────────────────────────
    if status in ("in_stock", "no_wholesalers", "timed_out", "error", "order_ready"):
        st.divider()
        if st.button("🔄 Start New Order"):
            for k in ["active_session_id", "active_medicine_name",
                      "active_quantity", "wholesaler_data",
                      "wholesaler_medicine", "order_medicine_input",
                      "order_quantity"]:
                st.session_state.pop(k, None)
            st.rerun()

    # ── Auto-refresh ──────────────────────────────────────────
    if status in ("pending", "requests_sent", "reply_received"):
        st.caption("🔄 Auto-refreshing every 5 seconds...")
        time.sleep(5)
        st.rerun()


def _get_order_request_id(session_id: str) -> int:
    db_path = os.getenv("DATABASE_PATH", "database/inventory.db")
    try:
        conn = sqlite3.connect(db_path)
        cur  = conn.cursor()
        cur.execute(
            "SELECT id FROM order_requests WHERE session_id=? ORDER BY id ASC LIMIT 1",
            (session_id,),
        )
        row = cur.fetchone()
        conn.close()
        return row[0] if row else 0
    except Exception:
        return 0
