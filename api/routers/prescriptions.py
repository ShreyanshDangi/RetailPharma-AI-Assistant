"""
api/routers/prescriptions.py
==============================
FastAPI router for the Prescription Reader module (M6).

Endpoints:
  POST /api/prescriptions/upload      → upload image, run full pipeline
  GET  /api/prescriptions/all         → list all saved prescriptions
  GET  /api/prescriptions/{id}        → get single prescription
  GET  /api/prescriptions/image/{id}  → view the original uploaded image

Mounted in api/main.py
"""

import os
import uuid
import shutil
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse

from modules.m6_prescription.checker import (
    process_prescription,
    get_all_prescriptions,
    get_prescription_by_id,
)
from modules.m6_prescription.models import (
    PrescriptionUploadResponse,
    PrescriptionListResponse,
    PrescriptionRecord,
)

router = APIRouter(prefix="/api/prescriptions", tags=["Prescription Reader"])

PRESCRIPTIONS_DIR = "data/prescriptions"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}


# ── UPLOAD AND PROCESS ────────────────────────────────────────

@router.post("/upload", response_model=PrescriptionUploadResponse, status_code=201)
async def upload_prescription(
    file:          UploadFile = File(...,  description="Prescription image (JPG/PNG)"),
    customer_name: str        = Form("Unknown", description="Customer's name (optional)"),
    auto_order:    bool       = Form(False,     description="Auto-trigger M4 ordering for out-of-stock medicines"),
):
    """
    Upload a prescription image and process it.

    Pipeline:
      1. Save the uploaded image to data/prescriptions/
      2. Tesseract OCR extracts raw text from the image
      3. Gemini AI identifies medicine names, dosages, frequencies
      4. Each medicine is checked against your M2 inventory
      5. If auto_order=True, M4 agent starts for out-of-stock medicines
      6. Returns full results with in-stock/out-of-stock status

    The result shows:
      - Green tick (✓) for medicines you have in stock
      - Red cross (✗) for medicines you need to order

    Example (using curl):
      curl -X POST http://localhost:8000/api/prescriptions/upload \\
        -F "file=@prescription.jpg" \\
        -F "customer_name=Rahul Sharma" \\
        -F "auto_order=false"
    """
    # ── Validate file type ────────────────────────────────────
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{ext}' not supported. "
                   f"Please upload: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # ── Save uploaded file ────────────────────────────────────
    os.makedirs(PRESCRIPTIONS_DIR, exist_ok=True)

    unique_name = f"rx_{uuid.uuid4().hex[:8]}{ext}"
    save_path   = os.path.join(PRESCRIPTIONS_DIR, unique_name)

    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    print(f"[M6 API] Saved prescription image: {save_path}")

    # ── Run the full pipeline ─────────────────────────────────
    try:
        result = process_prescription(
            image_path    = save_path,
            customer_name = customer_name,
            auto_order    = auto_order,
        )
        return result

    except Exception as e:
        # Clean up saved file if processing failed
        if os.path.exists(save_path):
            os.remove(save_path)
        raise HTTPException(
            status_code=500,
            detail=f"Prescription processing failed: {str(e)}"
        )


# ── LIST ALL ─────────────────────────────────────────────────

@router.get("/all", response_model=PrescriptionListResponse)
def list_all():
    """
    List all saved prescriptions, newest first.
    Used by M7 dashboard prescription history section.
    """
    return get_all_prescriptions()


# ── GET ONE ───────────────────────────────────────────────────

@router.get("/{prescription_id}", response_model=PrescriptionRecord)
def get_one(prescription_id: int):
    """Get a single prescription record by its database ID."""
    record = get_prescription_by_id(prescription_id)
    if not record:
        raise HTTPException(
            status_code=404,
            detail=f"Prescription id={prescription_id} not found"
        )
    return record


# ── VIEW IMAGE ────────────────────────────────────────────────

@router.get("/image/{prescription_id}")
def view_image(prescription_id: int):
    """
    Return the original prescription image for display in the dashboard.
    Used by M7 to show the uploaded prescription next to the results.
    """
    record = get_prescription_by_id(prescription_id)
    if not record:
        raise HTTPException(status_code=404, detail="Prescription not found")

    if not record.image_path or not os.path.exists(record.image_path):
        raise HTTPException(status_code=404, detail="Image file not found on disk")

    return FileResponse(
        path       = record.image_path,
        media_type = "image/jpeg",
    )
