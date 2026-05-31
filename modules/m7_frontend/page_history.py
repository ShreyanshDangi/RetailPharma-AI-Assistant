"""
modules/m7_frontend/page_history.py
======================================
Page 5 — Order History

What it does:
  - Summary stats: total orders, this month, total spent, avg response time
  - Full order table with PDF download links
  - Status update (mark as delivered)
  - Wholesaler management panel (add/view wholesalers)
"""

import streamlit as st
from datetime import datetime, date
from modules.m7_frontend.config import (
    api_get, api_post, api_put,
    format_inr, status_badge, API
)


def render():
    st.header("📜 Order History")

    # ── Tabs: Orders | Wholesalers ────────────────────────────
    tab1, tab2 = st.tabs(["📦 Orders", "🏪 Wholesaler Management"])

    # ════════════════════════════════════════════════════════
    # TAB 1 — ORDER HISTORY
    # ════════════════════════════════════════════════════════
    with tab1:
        orders_data = api_get("/api/orders/all")
        if orders_data is None:
            return

        orders    = orders_data.get("orders", [])
        total     = orders_data.get("total", 0)
        total_amt = orders_data.get("total_amount_all", 0.0)

        # Stats row
        this_month = sum(
            1 for o in orders
            if o.get("created_at", "")[:7] == date.today().strftime("%Y-%m")
        )

        scol1, scol2, scol3, scol4 = st.columns(4)
        scol1.metric("Total Orders",   total)
        scol2.metric("This Month",     this_month)
        scol3.metric("Total Spent",    format_inr(total_amt))
        scol4.metric("Active Orders",  sum(1 for o in orders if o.get("status") == "confirmed"))

        st.divider()

        if not orders:
            st.info(
                "No orders yet. Go to **Order Medicine** page, run the AI agent, "
                "and confirm an order to see it here."
            )
        else:
            # ── Orders list ───────────────────────────────────
            for order in orders:
                order_id    = order.get("id")
                med_name    = order.get("medicine_name", "")
                qty         = order.get("quantity", 0)
                w_name      = order.get("wholesaler_name", "")
                price_unit  = order.get("price_per_unit", 0.0)
                total_o     = order.get("total_amount", 0.0)
                status      = order.get("status", "confirmed")
                created     = order.get("created_at", "")[:16]
                delivered   = order.get("delivered_at", "")
                pdf_avail   = order.get("pdf_available", False)

                with st.container():
                    # Header row
                    hcol1, hcol2, hcol3 = st.columns([5, 2, 2])

                    with hcol1:
                        st.markdown(f"**#{order_id} — {med_name}**")
                        st.caption(
                            f"🏪 {w_name}  ·  "
                            f"📦 Qty: {qty}  ·  "
                            f"💰 {format_inr(price_unit)}/unit  ·  "
                            f"💳 Total: {format_inr(total_o)}"
                        )
                        st.caption(f"📅 Ordered: {created}")
                        if delivered:
                            st.caption(f"✅ Delivered: {delivered[:16]}")

                    with hcol2:
                        st.markdown(status_badge(status))

                        # Status update
                        if status == "confirmed":
                            if st.button(
                                "📦 Mark Delivered",
                                key=f"deliver_{order_id}",
                                use_container_width=True
                            ):
                                result = api_put(
                                    f"/api/orders/{order_id}/status",
                                    json={"new_status": "delivered"}
                                )
                                if result:
                                    st.success("Marked as delivered!")
                                    st.rerun()

                    with hcol3:
                        if pdf_avail:
                            pdf_url = f"{API}/api/orders/download-pdf/{order_id}"
                            st.markdown(f"📄 **[Download PDF]({pdf_url})**")
                        else:
                            st.caption("No PDF")

                    st.divider()

    # ════════════════════════════════════════════════════════
    # TAB 2 — WHOLESALER MANAGEMENT
    # ════════════════════════════════════════════════════════
    with tab2:
        st.subheader("🏪 Wholesalers")

        w_data = api_get("/api/wholesalers/all")
        if w_data:
            wholesalers = w_data.get("wholesalers", [])
            wcount      = w_data.get("total", 0)

            st.caption(f"{wcount} wholesaler(s) in system")

            for w in wholesalers:
                with st.expander(
                    f"🏪 {w['name']} · {len(w.get('companies', []))} companies"
                ):
                    wcol1, wcol2 = st.columns(2)
                    with wcol1:
                        st.markdown(f"**{w['name']}**")
                        st.caption(f"📍 {w.get('address', 'N/A')}")
                        st.caption(f"📱 {w.get('whatsapp_number', 'N/A')}")
                        st.caption(f"📧 {w.get('email', 'N/A')}")
                        active = "✅ Active" if w.get("is_active") else "❌ Inactive"
                        st.caption(active)

                    with wcol2:
                        st.markdown("**Companies stocked:**")
                        for company in w.get("companies", []):
                            st.caption(f"• {company}")

        st.divider()
        st.subheader("➕ Add New Wholesaler")
        st.caption(
            "Company names must match manufacturer names exactly. "
            "Check `data/processed/manufacturer_list.txt` for the exact list."
        )

        with st.form("add_wholesaler_form", clear_on_submit=True):
            wf_col1, wf_col2 = st.columns(2)
            with wf_col1:
                w_name  = st.text_input("Wholesaler Name *",    placeholder="Sharma Medical Wholesale")
                w_addr  = st.text_input("Address",              placeholder="12, Nehru Market, Jaipur")
                w_phone = st.text_input("WhatsApp Number *",    placeholder="+919876543210")
            with wf_col2:
                w_email = st.text_input("Email",                placeholder="sharma@example.com")
                w_companies = st.text_area(
                    "Companies they stock *\n(one per line)",
                    placeholder="Micro Labs Ltd\nCipla Ltd\nSun Pharmaceutical Industries Ltd",
                    height=120,
                )

            if st.form_submit_button("➕ Add Wholesaler", use_container_width=True):
                if not w_name or not w_phone or not w_companies:
                    st.error("Name, WhatsApp number, and at least one company are required.")
                else:
                    companies_list = [
                        c.strip() for c in w_companies.split("\n") if c.strip()
                    ]
                    result = api_post("/api/wholesalers/add", json={
                        "name":            w_name,
                        "address":         w_addr,
                        "whatsapp_number": w_phone,
                        "email":           w_email,
                        "companies":       companies_list,
                    })
                    if result:
                        st.success(
                            f"✅ Added {w_name} with {len(companies_list)} companies!"
                        )
                        st.rerun()
