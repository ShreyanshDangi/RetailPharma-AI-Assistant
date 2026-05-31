"""
modules/m7_frontend/page_inventory.py
========================================
Page 2 — My Inventory
Fixed: Add New Medicine is now inside an expander like Edit/Delete.
"""

import streamlit as st
import pandas as pd
from datetime import date
from modules.m7_frontend.config import (
    api_get, api_post, api_put, api_delete,
    format_inr
)


def render():
    st.header("📦 My Inventory")

    # ── Fetch data ────────────────────────────────────────────
    inv_data   = api_get("/api/inventory/all")
    alert_data = api_get("/api/inventory/alerts")

    if inv_data is None:
        return

    items = inv_data.get("items", [])
    total = inv_data.get("total", 0)

    # ── Stats row ─────────────────────────────────────────────
    expiry_total = 0
    low_total    = 0
    total_val    = 0.0

    if alert_data:
        expiry_total = alert_data.get("expiry", {}).get("total", 0)
        low_total    = alert_data.get("low_stock", {}).get("total", 0)

    for item in items:
        total_val += item.get("purchase_price", 0) * item.get("quantity", 0)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Medicines", total)
    col2.metric("Expiring Soon",   expiry_total,
                delta=f"-{expiry_total}" if expiry_total > 0 else None,
                delta_color="inverse")
    col3.metric("Low Stock",       low_total,
                delta=f"-{low_total}" if low_total > 0 else None,
                delta_color="inverse")
    col4.metric("Total Stock Value", format_inr(total_val))

    # ── Alert banners ─────────────────────────────────────────
    if alert_data and alert_data.get("has_alerts"):
        expiry_msg    = alert_data.get("expiry", {}).get("message", "")
        low_stock_msg = alert_data.get("low_stock", {}).get("message", "")
        if expiry_msg and "expired" in expiry_msg.lower():
            st.error(expiry_msg)
        elif expiry_msg and "⚠" in expiry_msg:
            st.warning(expiry_msg)
        if low_stock_msg and "⚠" in low_stock_msg:
            st.warning(low_stock_msg)

    st.divider()

    # ── Inventory table ───────────────────────────────────────
    if total == 0:
        st.info("Your inventory is empty. Add medicines using the form below.")
    else:
        rows = []
        for item in items:
            exp_days = item.get("expires_in_days", 999)
            if exp_days < 0:
                exp_label = f"🔴 EXPIRED ({abs(exp_days)}d ago)"
            elif exp_days <= 30:
                exp_label = f"🟠 {item['expiry_date']} ({exp_days}d)"
            else:
                exp_label = f"🟢 {item['expiry_date']}"

            qty       = item.get("quantity", 0)
            qty_label = f"⬇️ {qty}" if item.get("is_low_stock") else str(qty)

            rows.append({
                "ID":         item["id"],
                "Medicine":   item["medicine_name"],
                "Salt":       item.get("salt_composition", "")[:40],
                "Qty":        qty_label,
                "Expiry":     exp_label,
                "Buy Price":  format_inr(item.get("purchase_price", 0)),
                "Sell Price": format_inr(item.get("selling_price", 0)),
            })

        df = pd.DataFrame(rows)
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "ID": st.column_config.NumberColumn(width="small")
            },
        )

    st.divider()

    # ── EDIT / DELETE — expandable ────────────────────────────
    if total > 0:
        with st.expander("✏️ Edit or Delete a Medicine"):
            med_names = {item["medicine_name"]: item["id"] for item in items}
            selected  = st.selectbox(
                "Select medicine to edit", list(med_names.keys())
            )

            if selected:
                sel_item = next(
                    i for i in items if i["medicine_name"] == selected
                )
                sel_id = sel_item["id"]

                ecol1, ecol2, ecol3 = st.columns(3)
                with ecol1:
                    new_qty  = st.number_input(
                        "New quantity",
                        value=sel_item["quantity"],
                        min_value=0,
                    )
                with ecol2:
                    new_buy  = st.number_input(
                        "New buy price (₹)",
                        value=sel_item["purchase_price"],
                        min_value=0.0,
                    )
                with ecol3:
                    new_sell = st.number_input(
                        "New sell price (₹)",
                        value=sel_item["selling_price"],
                        min_value=0.0,
                    )

                new_expiry = st.date_input(
                    "New expiry date",
                    value=date.fromisoformat(sel_item["expiry_date"]),
                )

                ucol1, ucol2 = st.columns(2)
                with ucol1:
                    if st.button("💾 Save Changes", use_container_width=True):
                        result = api_put(
                            f"/api/inventory/{sel_id}",
                            json={
                                "quantity":       new_qty,
                                "purchase_price": new_buy,
                                "selling_price":  new_sell,
                                "expiry_date":    new_expiry.isoformat(),
                            },
                        )
                        if result:
                            st.success(f"✅ Updated {selected}")
                            st.rerun()

                with ucol2:
                    if st.button(
                        "🗑️ Delete", use_container_width=True, type="secondary"
                    ):
                        if api_delete(f"/api/inventory/{sel_id}"):
                            st.success(f"Deleted {selected}")
                            st.rerun()

    # ── ADD NEW MEDICINE — expandable ─────────────────────────
    with st.expander("➕ Add New Medicine"):
        with st.form("add_medicine_form", clear_on_submit=True):
            acol1, acol2 = st.columns(2)
            with acol1:
                med_name  = st.text_input(
                    "Medicine Name *",
                    placeholder="e.g. Dolo 650 Tablet",
                )
                salt      = st.text_input(
                    "Salt Composition",
                    placeholder="e.g. Paracetamol (650mg)",
                )
                mfr       = st.text_input(
                    "Manufacturer",
                    placeholder="e.g. Micro Labs Ltd",
                )
            with acol2:
                qty       = st.number_input("Quantity *",      min_value=1, value=10)
                expiry    = st.date_input(
                    "Expiry Date *", min_value=date.today()
                )
                buy_price = st.number_input(
                    "Purchase Price (₹) *", min_value=0.0, value=0.0
                )
                sel_price = st.number_input(
                    "Selling Price (₹) *",  min_value=0.0, value=0.0
                )

            submitted = st.form_submit_button(
                "➕ Add to Inventory", use_container_width=True
            )

            if submitted:
                if not med_name:
                    st.error("Medicine name is required.")
                else:
                    result = api_post("/api/inventory/add", json={
                        "medicine_name":    med_name,
                        "salt_composition": salt,
                        "manufacturer":     mfr,
                        "quantity":         qty,
                        "expiry_date":      expiry.isoformat(),
                        "purchase_price":   buy_price,
                        "selling_price":    sel_price,
                    })
                    if result:
                        st.success(f"✅ Added {med_name} to inventory!")
                        st.rerun()
