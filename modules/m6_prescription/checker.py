"""
modules/m6_prescription/checker.py
=====================================
The main M6 pipeline that connects all steps:

  Step 1: OCR         — extract raw text from the image (ocr.py)
  Step 2: Extract     — Gemini identifies medicine names (extractor.py)
  Step 3: Stock check — check each medicine against M2 inventory
  Step 4: Auto order  — trigger M4 agent for out-of-stock medicines

Also handles:
  - Saving prescription records to the DB
  - Returning the final CheckedMedicine list to M7

Public functions:
  process_prescription(image_path, customer_name, auto_order) → PrescriptionUploadResponse
  get_all_prescriptions()  → PrescriptionListResponse
  get_prescription_by_id(id) → PrescriptionRecord | None

Called by:
  - API routers/prescriptions.py → POST /api/prescriptions/upload
"""

import sqlite3
import os
import json
import requests
from datetime import datetime
from dotenv import load_dotenv

from modules.m6_prescription.ocr import extract_text_from_image
from modules.m6_prescription.extractor import extract_medicines_from_text
from modules.m2_inventory.crud import check_stock
from modules.m6_prescription.models import (
    CheckedMedicine,
    PrescriptionRecord,
    PrescriptionListResponse,
    PrescriptionUploadResponse,
    ExtractedMedicine,
)

load_dotenv()

DB_PATH   = os.getenv("DATABASE_PATH", "database/inventory.db")
API_BASE  = os.getenv("API_BASE_URL",  "http://localhost:8000")


# ─────────────────────────────────────────────────────────────
# DB HELPER
# ─────────────────────────────────────────────────────────────

def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ─────────────────────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────────────────────

def process_prescription(
    image_path:    str,
    customer_name: str = "Unknown",
    auto_order:    bool = False,
) -> PrescriptionUploadResponse:
    """
    Full prescription processing pipeline.

    Step 1 — OCR: Tesseract reads the prescription image → raw text
    Step 2 — Extract: Gemini identifies medicine names from raw text
    Step 3 — Stock check: check each medicine against M2 inventory
    Step 4 — Auto order: if auto_order=True, trigger M4 for missing ones

    Args:
        image_path:    Path to the saved prescription image
        customer_name: Customer's name (optional, for records)
        auto_order:    If True, automatically start M4 ordering for
                       all out-of-stock medicines

    Returns:
        PrescriptionUploadResponse with the full results table

    Called by:
        api/routers/prescriptions.py
    """
    print(f"\n[M6] Processing prescription for: {customer_name}")
    print(f"[M6] Image: {image_path}")

    # ── Step 1: OCR ───────────────────────────────────────────
    print("[M6] Step 1: Running Tesseract OCR...")
    ocr_result = extract_text_from_image(image_path)
    print(f"[M6]   Extracted {ocr_result.word_count} words (confidence: {ocr_result.confidence}%)")

    if ocr_result.warning:
        print(f"[M6]   Warning: {ocr_result.warning}")

    # ── Step 2: Extract medicines with Gemini ─────────────────
    print("[M6] Step 2: Extracting medicine names...")

    if ocr_result.is_readable:
        extracted = extract_medicines_from_text(ocr_result.raw_text)
    else:
        print("[M6]   OCR text not readable — skipping extraction")
        extracted = []

    print(f"[M6]   Found {len(extracted)} medicines in prescription")

    # ── Step 3: Stock check each medicine ─────────────────────
    print("[M6] Step 3: Checking stock for each medicine...")
    checked_medicines: list[CheckedMedicine] = []

    for med in extracted:
        stock = check_stock(med.medicine_name)

        status = "✓ In stock" if stock.found else "✗ Not in stock"
        if stock.is_expired:
            status = "✗ Expired"
        print(f"[M6]   {med.medicine_name}: {status} (qty: {stock.quantity})")

        checked_medicines.append(CheckedMedicine(
            medicine_name      = med.medicine_name,
            dosage             = med.dosage,
            frequency          = med.frequency,
            duration           = med.duration,
            in_stock           = stock.found,
            quantity_available = stock.quantity,
            order_needed       = not stock.found,
            order_session_id   = "",   # filled in Step 4 if auto_order
        ))

    # ── Step 4: Auto order for out-of-stock medicines ─────────
    order_session_ids = []
    auto_order_started = False

    if auto_order:
        out_of_stock = [m for m in checked_medicines if m.order_needed]
        if out_of_stock:
            print(f"[M6] Step 4: Auto-ordering {len(out_of_stock)} out-of-stock medicines...")
            for i, med in enumerate(checked_medicines):
                if med.order_needed:
                    session_id = _trigger_order(med.medicine_name, quantity=5)
                    if session_id:
                        checked_medicines[i].order_session_id = session_id
                        order_session_ids.append(session_id)
                        print(f"[M6]   Order started for {med.medicine_name} → session: {session_id}")
            auto_order_started = len(order_session_ids) > 0
        else:
            print("[M6] Step 4: All medicines in stock — no orders needed")

    # ── Save prescription record to DB ────────────────────────
    prescription_id = _save_prescription(
        customer_name   = customer_name,
        image_path      = image_path,
        raw_ocr_text    = ocr_result.raw_text,
        checked_meds    = checked_medicines,
        auto_order_done = auto_order_started,
    )

    # ── Build response ────────────────────────────────────────
    in_stock_count     = sum(1 for m in checked_medicines if m.in_stock)
    out_of_stock_count = sum(1 for m in checked_medicines if not m.in_stock)

    if len(checked_medicines) == 0:
        if ocr_result.is_readable:
            message = "No medicines found in prescription. Gemini could not identify any medicines."
        else:
            message = f"Could not read the image clearly. {ocr_result.warning or 'Please upload a clearer photo.'}"
    elif out_of_stock_count == 0:
        message = f"All {in_stock_count} medicines are in stock. No orders needed."
    elif auto_order_started:
        message = (
            f"{in_stock_count} medicines in stock. "
            f"AI ordering started for {out_of_stock_count} out-of-stock medicines."
        )
    else:
        message = (
            f"{in_stock_count} medicines in stock, "
            f"{out_of_stock_count} need to be ordered. "
            f"Click 'Order All Missing' to start AI ordering."
        )

    print(f"[M6] Done. {message}")

    return PrescriptionUploadResponse(
        prescription_id    = prescription_id,
        customer_name      = customer_name,
        image_path         = image_path,
        raw_ocr_text       = ocr_result.raw_text,
        medicines          = checked_medicines,
        total_medicines    = len(checked_medicines),
        in_stock_count     = in_stock_count,
        out_of_stock_count = out_of_stock_count,
        auto_order_started = auto_order_started,
        order_session_ids  = order_session_ids,
        message            = message,
    )


# ─────────────────────────────────────────────────────────────
# TRIGGER M4 ORDER (called during auto_order)
# ─────────────────────────────────────────────────────────────

def _trigger_order(medicine_name: str, quantity: int = 5) -> str:
    """
    Trigger the M4 agent to order an out-of-stock medicine.
    Calls the FastAPI endpoint — the server must be running.

    Returns the session_id if successful, "" if failed.
    """
    try:
        resp = requests.post(
            f"{API_BASE}/api/agent/order",
            json={"medicine_name": medicine_name, "quantity": quantity},
            timeout=5,
        )
        if resp.status_code in (200, 201, 202):
            data = resp.json()
            return data.get("session_id", "")
    except Exception as e:
        print(f"[M6] Could not trigger order for {medicine_name}: {e}")
    return ""


# ─────────────────────────────────────────────────────────────
# SAVE PRESCRIPTION TO DB
# ─────────────────────────────────────────────────────────────

def _save_prescription(
    customer_name:   str,
    image_path:      str,
    raw_ocr_text:    str,
    checked_meds:    list[CheckedMedicine],
    auto_order_done: bool,
) -> int:
    """Save prescription record to DB and return the new row ID."""
    conn = _get_conn()
    cur  = conn.cursor()
    now  = datetime.now().isoformat(sep=" ", timespec="seconds")

    meds_json = json.dumps([m.model_dump() for m in checked_meds])

    cur.execute(
        """
        INSERT INTO prescriptions
            (customer_name, image_path, raw_ocr_text,
             extracted_medicines, auto_order_triggered, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            customer_name,
            image_path,
            raw_ocr_text,
            meds_json,
            1 if auto_order_done else 0,
            now,
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return new_id


# ─────────────────────────────────────────────────────────────
# READ PRESCRIPTIONS
# ─────────────────────────────────────────────────────────────

def get_all_prescriptions() -> PrescriptionListResponse:
    """Return all prescriptions, newest first. Used by M7 history."""
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute("SELECT * FROM prescriptions ORDER BY created_at DESC")
    rows = cur.fetchall()
    conn.close()

    records = []
    for r in rows:
        try:
            meds_data = json.loads(r["extracted_medicines"] or "[]")
            meds      = [CheckedMedicine(**m) for m in meds_data]
        except Exception:
            meds = []

        records.append(PrescriptionRecord(
            id                   = r["id"],
            customer_name        = r["customer_name"] or "Unknown",
            image_path           = r["image_path"] or "",
            raw_ocr_text         = r["raw_ocr_text"] or "",
            extracted_medicines  = meds,
            auto_order_triggered = bool(r["auto_order_triggered"]),
            created_at           = r["created_at"] or "",
        ))

    return PrescriptionListResponse(prescriptions=records, total=len(records))


def get_prescription_by_id(prescription_id: int) -> PrescriptionRecord | None:
    """Get a single prescription by ID."""
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute("SELECT * FROM prescriptions WHERE id = ?", (prescription_id,))
    r = cur.fetchone()
    conn.close()

    if not r:
        return None

    try:
        meds_data = json.loads(r["extracted_medicines"] or "[]")
        meds      = [CheckedMedicine(**m) for m in meds_data]
    except Exception:
        meds = []

    return PrescriptionRecord(
        id                   = r["id"],
        customer_name        = r["customer_name"] or "Unknown",
        image_path           = r["image_path"] or "",
        raw_ocr_text         = r["raw_ocr_text"] or "",
        extracted_medicines  = meds,
        auto_order_triggered = bool(r["auto_order_triggered"]),
        created_at           = r["created_at"] or "",
    )
