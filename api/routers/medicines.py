"""
api/routers/medicines.py
=========================
FastAPI router that exposes M1 (Medicine Knowledge Base) as HTTP endpoints.

Endpoints:
  GET  /api/medicines/search?q=paracetamol         → top 5 results
  GET  /api/medicines/search?q=dolo&top_k=10       → top 10 results
  GET  /api/medicines/manufacturer?name=Dolo 650   → just the manufacturer
  GET  /api/medicines/validate?name=paracetamol    → best match or 404

Mounted in api/main.py under the prefix /api/medicines
"""

from fastapi import APIRouter, HTTPException, Query
from modules.m1_knowledge_base.search import (
    search_medicine,
    get_manufacturer_for_medicine,
    validate_medicine_name,
)
from modules.m1_knowledge_base.models import (
    SearchResponse,
    MedicineResult,
    MedicineDetailResponse,
)

router = APIRouter(prefix="/api/medicines", tags=["Medicine Knowledge Base"])


# ─────────────────────────────────────────────────────────────
# ENDPOINT 1 — Main search (used by M7 dashboard search bar)
# ─────────────────────────────────────────────────────────────

@router.get("/search", response_model=SearchResponse)
def search(
    q:     str = Query(..., min_length=1, description="Medicine name, salt, or keyword"),
    top_k: int = Query(5,  ge=1, le=20,  description="Number of results to return"),
):
    """
    Search medicines by brand name, salt composition, manufacturer, or use case.

    Examples:
      /api/medicines/search?q=paracetamol
      /api/medicines/search?q=dolo%20650
      /api/medicines/search?q=azithromycin&top_k=10
      /api/medicines/search?q=diabetes+sugar+control
      /api/medicines/search?q=Micro+Labs

    Returns top matching medicines sorted by similarity score (highest first).
    """
    results = search_medicine(query=q, top_k=top_k)

    return SearchResponse(
        query=q,
        results=results,
        total=len(results),
    )


# ─────────────────────────────────────────────────────────────
# ENDPOINT 2 — Manufacturer lookup (used by M3 mapper)
# ─────────────────────────────────────────────────────────────

@router.get("/manufacturer")
def get_manufacturer(
    name: str = Query(..., description="Medicine brand name or salt name"),
):
    """
    Returns the manufacturer of the best-matching medicine.
    M3 calls this to find which wholesalers to contact.

    Example:
      /api/medicines/manufacturer?name=Dolo%20650
      → {"medicine_name": "Dolo 156.25mg Suspension", "manufacturer": "Micro Labs Ltd"}
    """
    manufacturer = get_manufacturer_for_medicine(name)

    if not manufacturer:
        raise HTTPException(
            status_code=404,
            detail=f"No medicine found matching '{name}'. "
                   f"Try a different name or salt composition."
        )

    # Also return the matched brand name for transparency
    results = search_medicine(name, top_k=1)
    matched_brand = results[0].brand_name if results else name

    return {
        "queried_name":  name,
        "matched_brand": matched_brand,
        "manufacturer":  manufacturer,
    }


# ─────────────────────────────────────────────────────────────
# ENDPOINT 3 — Validate medicine name (used by M6 prescription)
# ─────────────────────────────────────────────────────────────

@router.get("/validate", response_model=MedicineResult)
def validate(
    name: str = Query(..., description="Medicine name to validate (e.g. from OCR)"),
):
    """
    Validates a medicine name against the knowledge base.
    M6 uses this to clean up noisy names extracted from prescription images.

    Returns the best match if similarity > 30%, else 404.

    Example:
      /api/medicines/validate?name=Paracetmol   ← typo
      → matches Paracetamol medicines correctly
    """
    result = validate_medicine_name(name)

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"Could not validate '{name}' — no confident match found in database."
        )

    return result
