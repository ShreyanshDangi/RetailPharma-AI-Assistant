"""
modules/m7_frontend/page_prescription.py
==========================================
Page 4 — Upload Prescription

What it does:
  1. Image uploader (JPG/PNG of prescription)
  2. Customer name field
  3. Sends to M6 pipeline: OCR → Gemini extract → stock check
  4. Shows results as green (in stock) / red (need to order) table
  5. "Order All Missing" button triggers M4 for each out-of-stock medicine
  6. Prescription history table at the bottom
"""

import streamlit as st
import requests
from modules.m7_frontend.config import api_get, api_post, API


def render():
    st.header("📋 Prescription Reader")
    st.caption("Upload a prescription photo — AI reads it and checks your stock automatically")

    # ── Upload form ───────────────────────────────────────────
    with st.container():
        ucol1, ucol2 = st.columns([2, 1])

        with ucol1:
            uploaded_file = st.file_uploader(
                "Upload Prescription Image",
                type=["jpg", "jpeg", "png", "bmp", "tiff"],
                help="Take a clear photo of the prescription. "
                     "Printed prescriptions work better than handwritten ones."
            )

        with ucol2:
            customer_name = st.text_input(
                "Customer Name (optional)",
                placeholder="e.g. Rahul Sharma",
            )
            auto_order = st.toggle(
                "Auto-order missing medicines",
                value=False,
                help="If ON, AI agent automatically starts ordering "
                     "medicines that are not in your stock."
            )

    if uploaded_file:
        # Preview the uploaded image
        st.image(uploaded_file, caption="Uploaded prescription", width=400)

        if st.button("🔍 Read Prescription & Check Stock",
                     use_container_width=True, type="primary"):

            with st.spinner("Running OCR and checking stock... (may take 5-10 seconds)"):
                # Send as multipart form data
                files  = {"file": (uploaded_file.name, uploaded_file.getvalue(),
                                   uploaded_file.type)}
                fdata  = {
                    "customer_name": customer_name or "Unknown",
                    "auto_order":    str(auto_order).lower(),
                }

                try:
                    resp = requests.post(
                        f"{API}/api/prescriptions/upload",
                        files=files,
                        data=fdata,
                        timeout=60,
                    )
                    if resp.status_code in (200, 201):
                        result = resp.json()
                        st.session_state["prescription_result"] = result
                        st.rerun()
                    else:
                        st.error(f"API error {resp.status_code}: {resp.text[:300]}")
                except Exception as e:
                    st.error(f"Upload failed: {e}")

    # ── Prescription Results ──────────────────────────────────
    if "prescription_result" in st.session_state:
        result = st.session_state["prescription_result"]

        st.divider()
        st.subheader("📊 Prescription Results")

        # Summary stats
        rcol1, rcol2, rcol3 = st.columns(3)
        rcol1.metric("Total Medicines Found", result.get("total_medicines", 0))
        rcol2.metric("✅ In Stock",            result.get("in_stock_count", 0))
        rcol3.metric("❌ Need to Order",        result.get("out_of_stock_count", 0))

        st.info(result.get("message", ""))

        # Raw OCR text expander
        raw_text = result.get("raw_ocr_text", "")
        if raw_text:
            with st.expander("🔍 Raw OCR Text (what Tesseract extracted)"):
                st.text(raw_text[:1000] + ("..." if len(raw_text) > 1000 else ""))

        medicines = result.get("medicines", [])

        if not medicines:
            st.warning(
                "No medicines were identified. Try uploading a clearer image "
                "or a printed prescription."
            )
        else:
            st.markdown("### Medicine-by-Medicine Results")

            out_of_stock_meds = []

            for med in medicines:
                in_stock = med.get("in_stock", False)

                with st.container():
                    mcol1, mcol2, mcol3 = st.columns([4, 2, 2])

                    with mcol1:
                        icon = "✅" if in_stock else "❌"
                        st.markdown(f"{icon} **{med.get('medicine_name', '')}**")
                        details = []
                        if med.get("dosage"):     details.append(f"💊 {med['dosage']}")
                        if med.get("frequency"):  details.append(f"🕐 {med['frequency']}")
                        if med.get("duration"):   details.append(f"📅 {med['duration']}")
                        if details:
                            st.caption("  ·  ".join(details))

                    with mcol2:
                        if in_stock:
                            qty = med.get("quantity_available", 0)
                            st.success(f"In stock: {qty} units")
                        else:
                            st.error("Not in stock")
                            out_of_stock_meds.append(med.get("medicine_name", ""))

                    with mcol3:
                        session_id = med.get("order_session_id", "")
                        if session_id:
                            st.info(f"🤖 Ordering...\n`{session_id[:8]}`")
                        elif not in_stock:
                            # Individual order button
                            if st.button(
                                f"🛒 Order",
                                key=f"order_rx_{med.get('medicine_name', '')}",
                                use_container_width=True
                            ):
                                order_result = api_post("/api/agent/order", json={
                                    "medicine_name": med.get("medicine_name"),
                                    "quantity":      5,
                                })
                                if order_result:
                                    sid = order_result.get("session_id", "")
                                    st.success(f"Agent started: {sid[:8]}")
                                    st.session_state["active_session_id"]    = sid
                                    st.session_state["active_medicine_name"] = med.get("medicine_name")

                    st.divider()

            # ── Order All Missing button ──────────────────────
            if out_of_stock_meds and not result.get("auto_order_started"):
                st.warning(f"{len(out_of_stock_meds)} medicine(s) not in stock.")
                if st.button(
                    f"🚀 Order All Missing ({len(out_of_stock_meds)} medicines)",
                    use_container_width=True,
                    type="primary",
                ):
                    for med_name in out_of_stock_meds:
                        order_result = api_post("/api/agent/order", json={
                            "medicine_name": med_name,
                            "quantity":      5,
                        })
                        if order_result:
                            st.success(f"✅ Order started for {med_name}")
                    st.info("Go to **Order Medicine** page to monitor agent status.")

            elif result.get("auto_order_started"):
                sessions = result.get("order_session_ids", [])
                st.success(
                    f"✅ Auto-ordering started for {len(sessions)} medicines. "
                    f"Go to **Order Medicine** page to monitor status."
                )

        # Clear results button
        if st.button("🔄 Upload Another Prescription"):
            st.session_state.pop("prescription_result", None)
            st.rerun()

    # ── Prescription History ──────────────────────────────────
    st.divider()
    st.subheader("📚 Prescription History")

    hist = api_get("/api/prescriptions/all")
    if hist:
        prescriptions = hist.get("prescriptions", [])
        if not prescriptions:
            st.caption("No prescriptions uploaded yet.")
        else:
            for rx in prescriptions[:10]:   # show last 10
                meds    = rx.get("extracted_medicines", [])
                in_stk  = sum(1 for m in meds if m.get("in_stock"))
                out_stk = sum(1 for m in meds if not m.get("in_stock"))

                with st.expander(
                    f"📋 {rx.get('customer_name', 'Unknown')} · "
                    f"{rx.get('created_at', '')[:16]} · "
                    f"{len(meds)} medicines"
                ):
                    hcol1, hcol2 = st.columns(2)
                    hcol1.metric("In Stock",    in_stk)
                    hcol2.metric("Not in Stock", out_stk)

                    for m in meds:
                        icon = "✅" if m.get("in_stock") else "❌"
                        st.caption(f"{icon} {m.get('medicine_name', '')} — {m.get('dosage', '')}")
