"""
modules/m7_frontend/page_history.py
======================================
Page 5 — Order History
Fixed: Wholesaler Management now has Edit and Delete options.
"""

import streamlit as st
from datetime import date
from modules.m7_frontend.config import (
    api_get, api_post, api_put, api_delete,
    format_inr, status_badge, API
)


def render():
    st.header("📜 Order History")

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

        this_month = sum(
            1 for o in orders
            if o.get("created_at", "")[:7] == date.today().strftime("%Y-%m")
        )

        scol1, scol2, scol3, scol4 = st.columns(4)
        scol1.metric("Total Orders",   total)
        scol2.metric("This Month",     this_month)
        scol3.metric("Total Spent",    format_inr(total_amt))
        scol4.metric("Active Orders",
                     sum(1 for o in orders if o.get("status") == "confirmed"))

        st.divider()

        if not orders:
            st.info(
                "No orders yet. Go to **Order Medicine**, run the AI agent, "
                "and confirm an order to see it here."
            )
        else:
            for order in orders:
                order_id   = order.get("id")
                med_name   = order.get("medicine_name", "")
                qty        = order.get("quantity", 0)
                w_name     = order.get("wholesaler_name", "")
                price_unit = order.get("price_per_unit", 0.0)
                total_o    = order.get("total_amount", 0.0)
                status     = order.get("status", "confirmed")
                created    = order.get("created_at", "")[:16]
                delivered  = order.get("delivered_at", "")
                pdf_avail  = order.get("pdf_available", False)

                with st.container():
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
                        if status == "confirmed":
                            if st.button(
                                "📦 Mark Delivered",
                                key=f"deliver_{order_id}",
                                use_container_width=True,
                            ):
                                result = api_put(
                                    f"/api/orders/{order_id}/status",
                                    json={"new_status": "delivered"},
                                )
                                if result:
                                    _add_to_inventory(
                                        medicine_name=med_name,
                                        quantity=qty,
                                        price_paid=price_unit,
                                        wholesaler=w_name,
                                        order_id=order_id,
                                    )
                                    st.rerun()

                    with hcol3:
                        if pdf_avail:
                            st.markdown(
                                f"📄 **[Download PDF]"
                                f"({API}/api/orders/download-pdf/{order_id})**"
                            )
                        else:
                            st.caption("No PDF")

                    st.divider()

    # ════════════════════════════════════════════════════════
    # TAB 2 — WHOLESALER MANAGEMENT
    # ════════════════════════════════════════════════════════
    with tab2:
        st.subheader("🏪 Wholesaler Management")

        w_data      = api_get("/api/wholesalers/all")
        wholesalers = w_data.get("wholesalers", []) if w_data else []
        wcount      = w_data.get("total", 0) if w_data else 0

        st.caption(f"{wcount} wholesaler(s) in system")
        st.divider()

        # ── VIEW + EDIT + DELETE ──────────────────────────────
        for w in wholesalers:
            with st.expander(
                f"🏪 {w['name']} · "
                f"{len(w.get('companies', []))} companies · "
                f"📱 {w.get('whatsapp_number', '')}"
            ):
                # ── Current details ───────────────────────────
                dcol1, dcol2 = st.columns(2)
                with dcol1:
                    st.markdown(f"**{w['name']}**")
                    st.caption(f"📍 {w.get('address', 'N/A')}")
                    st.caption(f"📱 {w.get('whatsapp_number', 'N/A')}")
                    st.caption(f"📧 {w.get('email', 'N/A')}")
                    st.caption(
                        "✅ Active" if w.get("is_active") else "❌ Inactive"
                    )
                with dcol2:
                    st.markdown("**Companies stocked:**")
                    for company in w.get("companies", []):
                        st.caption(f"• {company}")

                st.divider()

                # ── Edit form ─────────────────────────────────
                st.markdown("**✏️ Edit this wholesaler**")

                wid = w["id"]

                ecol1, ecol2 = st.columns(2)
                with ecol1:
                    new_name  = st.text_input(
                        "Name",
                        value=w["name"],
                        key=f"w_name_{wid}",
                    )
                    new_addr  = st.text_input(
                        "Address",
                        value=w.get("address", ""),
                        key=f"w_addr_{wid}",
                    )
                    new_phone = st.text_input(
                        "WhatsApp Number",
                        value=w.get("whatsapp_number", ""),
                        key=f"w_phone_{wid}",
                    )
                with ecol2:
                    new_email = st.text_input(
                        "Email",
                        value=w.get("email", ""),
                        key=f"w_email_{wid}",
                    )
                    new_cos   = st.text_area(
                        "Companies (one per line)",
                        value="\n".join(w.get("companies", [])),
                        height=120,
                        key=f"w_cos_{wid}",
                    )

                bcol1, bcol2 = st.columns(2)

                with bcol1:
                    if st.button("💾 Save Changes", key=f"w_save_{wid}", use_container_width=True):
                        companies_list = [c.strip() for c in new_cos.split("\n") if c.strip()]
                        from modules.m3_wholesaler.crud import update_wholesaler
                        ok = update_wholesaler(wid, {
                            "name":            new_name,
                            "address":         new_addr,
                            "whatsapp_number": new_phone,
                            "email":           new_email,
                            "companies":       companies_list,
                        })
                        if ok:
                            st.success(f"✅ {new_name} updated successfully!")
                            st.rerun()
                        else:
                            st.error("Failed to update wholesaler.")

                with bcol2:
                    if st.button(
                        "🗑️ Delete Wholesaler",
                        key=f"w_del_{wid}",
                        use_container_width=True,
                        type="secondary",
                    ):
                        if api_delete(f"/api/wholesalers/{wid}"):
                            st.success(f"✅ {w['name']} deleted.")
                            st.rerun()
                        else:
                            st.error("Failed to delete wholesaler.")

        st.divider()

        # ── ADD NEW WHOLESALER ────────────────────────────────
        with st.expander("➕ Add New Wholesaler"):
            st.caption(
                "Company names must match manufacturer names exactly. "
                "Check `data/processed/manufacturer_list.txt` for the full list."
            )
            with st.form("add_wholesaler_form", clear_on_submit=True):
                wf1, wf2 = st.columns(2)
                with wf1:
                    w_name  = st.text_input(
                        "Wholesaler Name *",
                        placeholder="Sharma Medical Wholesale",
                    )
                    w_addr  = st.text_input(
                        "Address",
                        placeholder="12, Nehru Market, Jaipur",
                    )
                    w_phone = st.text_input(
                        "WhatsApp Number *",
                        placeholder="+919876543210",
                    )
                with wf2:
                    w_email = st.text_input(
                        "Email",
                        placeholder="sharma@example.com",
                    )
                    w_cos   = st.text_area(
                        "Companies they stock * (one per line)",
                        placeholder="Micro Labs Ltd\nCipla Ltd",
                        height=120,
                    )

                if st.form_submit_button(
                    "➕ Add Wholesaler", use_container_width=True
                ):
                    if not w_name or not w_phone or not w_cos:
                        st.error(
                            "Name, WhatsApp, and at least one company are required."
                        )
                    else:
                        companies_list = [
                            c.strip()
                            for c in w_cos.split("\n")
                            if c.strip()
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
                                f"✅ Added {w_name} with "
                                f"{len(companies_list)} companies!"
                            )
                            st.rerun()


# ─────────────────────────────────────────────────────────────
# AUTO-ADD TO INVENTORY ON DELIVERY
# ─────────────────────────────────────────────────────────────

def _add_to_inventory(
    medicine_name: str,
    quantity:      int,
    price_paid:    float,
    wholesaler:    str,
    order_id:      int,
):
    from datetime import timedelta

    search_result = api_get(
        "/api/medicines/search",
        params={"q": medicine_name, "top_k": 1},
    )

    salt         = ""
    manufacturer = wholesaler

    if search_result and search_result.get("results"):
        top          = search_result["results"][0]
        salt         = top.get("salt_composition", "")
        manufacturer = top.get("manufacturer", wholesaler)

    expiry        = (date.today() + __import__("datetime").timedelta(days=730)).isoformat()
    selling_price = round(price_paid * 1.25, 2)

    existing = api_get("/api/inventory/check", params={"name": medicine_name})

    if existing and existing.get("found"):
        med_id  = existing.get("medicine_id", 0)
        old_qty = existing.get("quantity", 0)
        new_qty = old_qty + quantity
        update  = api_put(f"/api/inventory/{med_id}", json={"quantity": new_qty})
        if update:
            st.success(
                f"✅ Order #{order_id} marked as delivered!\n\n"
                f"📦 **{medicine_name}** quantity updated: "
                f"{old_qty} → **{new_qty}** units."
            )
    else:
        result = api_post("/api/inventory/add", json={
            "medicine_name":    medicine_name,
            "salt_composition": salt,
            "manufacturer":     manufacturer,
            "quantity":         quantity,
            "expiry_date":      expiry,
            "purchase_price":   price_paid,
            "selling_price":    selling_price,
        })
        if result:
            st.success(
                f"✅ Order #{order_id} marked as delivered!\n\n"
                f"📦 **{medicine_name}** added to inventory — "
                f"**{quantity} units** at ₹{price_paid}/unit.\n\n"
                f"💡 Default expiry: {expiry}. "
                f"Update on My Inventory page if needed."
            )
