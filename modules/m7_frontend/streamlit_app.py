"""
modules/m7_frontend/streamlit_app.py
=======================================
PharmAI — Main Streamlit Dashboard
Fixed: page navigation no longer resets on button clicks.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

st.set_page_config(
    page_title="PharmAI — Medicine Retailer",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded",
)

from modules.m7_frontend.config import check_api_health, api_get
from modules.m7_frontend import (
    page_search,
    page_inventory,
    page_order,
    page_prescription,
    page_history,
)

# ── Page list ─────────────────────────────────────────────────
PAGES = [
    "🔍 Search Medicine",
    "📦 My Inventory",
    "🤖 Order Medicine",
    "📋 Prescription",
    "📜 Order History",
]

# ── Initialise current page in session state (never reset it) ─
if "current_page" not in st.session_state:
    st.session_state["current_page"] = "🔍 Search Medicine"

# ── If another page requested a navigation, honour it once ────
if "navigate_to" in st.session_state:
    st.session_state["current_page"] = st.session_state.pop("navigate_to")

# ─────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 💊 PharmAI")
    st.caption("AI-powered Medicine Retailer")
    st.divider()

    for page in PAGES:
        is_active = st.session_state["current_page"] == page
        label     = f"**{page}**" if is_active else page

        if st.button(
            label,
            key=f"nav_{page}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state["current_page"] = page
            st.rerun()

    st.divider()

    # API health
    if check_api_health():
        st.success("🟢 API server: online")
    else:
        st.error("🔴 API server: offline")
        st.caption("Run:")
        st.code("uvicorn api.main:app --reload --port 8000", language="bash")

    st.divider()

    # Quick stats
    inv_data = api_get("/api/inventory/all")
    if inv_data:
        st.caption(f"💊 {inv_data.get('total', 0)} medicines in stock")

    alert_data = api_get("/api/inventory/alerts")
    if alert_data:
        expiry_cnt = alert_data.get("expiry", {}).get("total", 0)
        low_cnt    = alert_data.get("low_stock", {}).get("total", 0)
        if expiry_cnt > 0:
            st.warning(f"⚠️ {expiry_cnt} medicine(s) expiring soon")
        if low_cnt > 0:
            st.warning(f"⬇️ {low_cnt} medicine(s) low on stock")

    st.divider()
    st.caption("v1.0 · Built with LangGraph + Gemini")

# ─────────────────────────────────────────────────────────────
# RENDER CURRENT PAGE
# ─────────────────────────────────────────────────────────────
current = st.session_state["current_page"]

if current == "🔍 Search Medicine":
    page_search.render()
elif current == "📦 My Inventory":
    page_inventory.render()
elif current == "🤖 Order Medicine":
    page_order.render()
elif current == "📋 Prescription":
    page_prescription.render()
elif current == "📜 Order History":
    page_history.render()
