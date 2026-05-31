"""
modules/m7_frontend/page_search.py
=====================================
Page 1 — Search Medicine
Fixed: Order button uses navigate_to so page_order keeps its state.
"""

import streamlit as st
from modules.m7_frontend.config import api_get, schedule_badge


def render():
    st.header("🔍 Search Medicine")
    st.caption("Search by brand name, salt composition, manufacturer, or use case")

    col1, col2 = st.columns([4, 1])
    with col1:
        query = st.text_input(
            "Search",
            placeholder="e.g. paracetamol, azithromycin 500, diabetes tablet, Micro Labs...",
            label_visibility="collapsed",
        )
    with col2:
        top_k = st.selectbox("Results", [5, 10, 15], label_visibility="collapsed")

    # Quick example buttons
    if not query:
        st.info("👆 Type a medicine name, salt, or keyword to search across 11,498 medicines")
        st.markdown("**Quick searches:**")
        examples = ["paracetamol", "azithromycin 500", "diabetes metformin",
                    "blood pressure", "Micro Labs"]
        cols = st.columns(len(examples))
        for col, ex in zip(cols, examples):
            with col:
                if st.button(ex, use_container_width=True, key=f"ex_{ex}"):
                    st.session_state["search_prefill"] = ex
                    st.rerun()

    # Pick up example click
    if "search_prefill" in st.session_state and not query:
        query = st.session_state.pop("search_prefill")

    if not query:
        return

    # ── Search ────────────────────────────────────────────────
    with st.spinner(f"Searching for '{query}'..."):
        data = api_get("/api/medicines/search", params={"q": query, "top_k": top_k})

    if not data:
        return

    results = data.get("results", [])
    total   = data.get("total", 0)

    if total == 0:
        st.warning(f"No medicines found for '{query}'. Try a different name or salt.")
        return

    st.success(f"Found {total} matches for **'{query}'**")
    st.divider()

    for i, med in enumerate(results):
        with st.container():
            col1, col2, col3 = st.columns([5, 2, 2])

            with col1:
                score = med.get("similarity_score", 0)
                st.markdown(f"**{med['brand_name']}**  `{score:.1f}% match`")
                st.caption(f"💊 {med['salt_composition']}")
                st.caption(f"🏭 {med['manufacturer']}")
                b1, b2 = st.columns(2)
                with b1:
                    st.caption(f"📋 {schedule_badge(med.get('schedule_type', 'OTC'))}")
                with b2:
                    st.caption(f"🗂 {med.get('category', '')}")

            with col2:
                if st.button("📦 Check Stock",
                             key=f"stock_{i}_{med['medicine_id']}",
                             use_container_width=True):
                    stock = api_get("/api/inventory/check",
                                    params={"name": med["brand_name"]})
                    if stock:
                        if stock["found"]:
                            st.success(f"✅ In stock: {stock['quantity']} units")
                        elif stock.get("is_expired"):
                            st.error("🔴 Expired")
                        else:
                            st.error("❌ Not in stock")

            with col3:
                if st.button("🛒 Order",
                             key=f"order_{i}_{med['medicine_id']}",
                             use_container_width=True):
                    # Store medicine name AND navigate to Order page
                    st.session_state["order_medicine_input"] = med["brand_name"]
                    st.session_state["navigate_to"]          = "🤖 Order Medicine"
                    # Clear any previous wholesaler/agent data
                    for k in ["wholesaler_data", "wholesaler_medicine",
                              "active_session_id", "active_medicine_name",
                              "active_quantity"]:
                        st.session_state.pop(k, None)
                    st.rerun()

            st.divider()

    if results:
        with st.expander("ℹ️ View uses for top result"):
            top = results[0]
            st.markdown(f"**{top['brand_name']}**")
            st.write(top.get("uses", "No uses information available."))
