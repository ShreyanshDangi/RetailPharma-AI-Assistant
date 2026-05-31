"""
modules/m7_frontend/page_search.py
=====================================
Page 1 — Search Medicine
Fixed: Stock status shown automatically on every result card.
No "Check Stock" button needed anymore.
"""

import streamlit as st
from modules.m7_frontend.config import api_get, schedule_badge


def render():
    st.header("🔍 Search Medicine")
    st.caption("Search by brand name, salt composition, manufacturer, or use case")

    # ── Search bar ────────────────────────────────────────────
    query = st.text_input(
        "Search",
        placeholder="e.g. paracetamol, azithromycin 500, diabetes tablet, Micro Labs...",
        label_visibility="collapsed",
    )

    # ── Quick example buttons ─────────────────────────────────
    if not query:
        st.info("👆 Type a medicine name, salt, or keyword to search across 11,498 medicines")
        st.markdown("**Quick searches:**")
        examples = [
            "paracetamol", "azithromycin 500",
            "diabetes metformin", "blood pressure", "Micro Labs"
        ]
        cols = st.columns(len(examples))
        for col, ex in zip(cols, examples):
            with col:
                if st.button(ex, use_container_width=True, key=f"ex_{ex}"):
                    st.session_state["search_prefill"] = ex
                    st.rerun()

    if "search_prefill" in st.session_state and not query:
        query = st.session_state.pop("search_prefill")

    if not query:
        return

    # ── Run search ────────────────────────────────────────────
    with st.spinner(f"Searching for '{query}'..."):
        data = api_get("/api/medicines/search", params={"q": query, "top_k": 5})

    if not data:
        return

    results = data.get("results", [])
    total   = data.get("total", 0)

    if total == 0:
        st.warning(
            f"No medicines found for '{query}'. "
            "Try the salt name, partial name, or manufacturer."
        )
        return

    st.success(f"Found {total} matches for **'{query}'**")
    st.divider()

    # ── Result cards ──────────────────────────────────────────
    for i, med in enumerate(results):
        with st.container():
            col1, col2 = st.columns([6, 2])

            with col1:
                score = med.get("similarity_score", 0)
                st.markdown(f"**{med['brand_name']}**  `{score:.1f}% match`")
                st.caption(f"💊 {med['salt_composition']}")
                st.caption(f"🏭 {med['manufacturer']}")

                b1, b2 = st.columns(2)
                with b1:
                    st.caption(
                        f"📋 {schedule_badge(med.get('schedule_type', 'OTC'))}"
                    )
                with b2:
                    st.caption(f"🗂 {med.get('category', '')}")

                # ── Auto stock status ─────────────────────────
                stock = api_get(
                    "/api/inventory/check",
                    params={"name": med["brand_name"]},
                )
                if stock:
                    if stock.get("is_expired"):
                        st.error(f"🔴 In stock but EXPIRED")
                    elif stock.get("found"):
                        qty = stock.get("quantity", 0)
                        st.success(f"✅ In stock — {qty} units available")
                    else:
                        st.warning("❌ Not in your stock")

            with col2:
                st.write("")  # spacing
                st.write("")
                if st.button(
                    "🛒 Order",
                    key=f"order_{i}_{med['medicine_id']}",
                    use_container_width=True,
                ):
                    st.session_state["order_medicine_input"] = med["brand_name"]
                    st.session_state["navigate_to"]          = "🤖 Order Medicine"
                    for k in [
                        "wholesaler_data", "wholesaler_medicine",
                        "active_session_id", "active_medicine_name",
                        "active_quantity",
                    ]:
                        st.session_state.pop(k, None)
                    st.rerun()

            st.divider()

    # ── Uses expander for top result ──────────────────────────
    if results:
        with st.expander("ℹ️ View uses for top result"):
            top = results[0]
            st.markdown(f"**{top['brand_name']}**")
            st.write(top.get("uses", "No uses information available."))
