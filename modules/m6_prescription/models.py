"""
modules/m6_prescription/models.py
====================================
Pydantic schemas for the Prescription Reader module.

Used by:
  - M6 ocr.py, extractor.py, checker.py
  - API routers/prescriptions.py
  - M7 dashboard (prescription results page)
"""

from pydantic import BaseModel, Field
from typing import Optional


# ─────────────────────────────────────────────────────────────
# EXTRACTED MEDICINE — what Gemini extracts from OCR text
# ─────────────────────────────────────────────────────────────

class ExtractedMedicine(BaseModel):
    """
    A single medicine extracted from a prescription by Gemini AI.
    Raw extraction — before stock check.
    """
    medicine_name: str   = ""    # e.g. "Azithromycin 500mg"
    dosage:        str   = ""    # e.g. "500mg"
    frequency:     str   = ""    # e.g. "1 tab twice daily", "BD", "TDS"
    duration:      str   = ""    # e.g. "5 days", "1 week"


# ─────────────────────────────────────────────────────────────
# CHECKED MEDICINE — after stock check against M2 inventory
# ─────────────────────────────────────────────────────────────

class CheckedMedicine(BaseModel):
    """
    An extracted medicine after checking against your shop's inventory.
    This is what the prescription results page shows (green/red).
    """
    medicine_name:      str
    dosage:             str
    frequency:          str
    duration:           str
    in_stock:           bool    # True = you have it, False = need to order
    quantity_available: int     # 0 if not in stock
    order_needed:       bool    # same as not in_stock (convenience field)
    order_session_id:   str     # set if auto_order=True triggered M4


# ─────────────────────────────────────────────────────────────
# PRESCRIPTION RECORD — stored in DB
# ─────────────────────────────────────────────────────────────

class PrescriptionRecord(BaseModel):
    """
    A saved prescription record from the DB.
    Returned by GET /api/prescriptions/all
    """
    id:                  int
    customer_name:       str
    image_path:          str
    raw_ocr_text:        str
    extracted_medicines: list[CheckedMedicine]
    auto_order_triggered: bool
    created_at:          str


class PrescriptionListResponse(BaseModel):
    """Returned by GET /api/prescriptions/all"""
    prescriptions: list[PrescriptionRecord]
    total:         int


# ─────────────────────────────────────────────────────────────
# UPLOAD RESPONSE — returned after processing a prescription
# ─────────────────────────────────────────────────────────────

class PrescriptionUploadResponse(BaseModel):
    """
    Full response after uploading and processing a prescription image.
    M7 dashboard renders this as the green/red results table.
    """
    prescription_id:    int
    customer_name:      str
    image_path:         str
    raw_ocr_text:       str
    medicines:          list[CheckedMedicine]
    total_medicines:    int
    in_stock_count:     int
    out_of_stock_count: int
    auto_order_started: bool
    order_session_ids:  list[str]    # M4 session IDs if auto_order=True
    message:            str


# ─────────────────────────────────────────────────────────────
# OCR RESULT — internal, passed from ocr.py to extractor.py
# ─────────────────────────────────────────────────────────────

class OCRResult(BaseModel):
    """
    Raw OCR output before Gemini processing.
    Internal model — not exposed via API.
    """
    raw_text:     str     # full text extracted by Tesseract
    confidence:   float   # Tesseract confidence score 0-100
    word_count:   int
    is_readable:  bool    # False if OCR extracted very little text
    warning:      str     # e.g. "Low confidence — blurry image"
