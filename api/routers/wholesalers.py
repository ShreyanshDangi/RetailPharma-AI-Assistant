"""
api/routers/wholesalers.py
============================
FastAPI router for the Wholesaler Mapping module (M3).

Endpoints:
  POST   /api/wholesalers/add                       → add a wholesaler
  GET    /api/wholesalers/all                       → list all wholesalers
  GET    /api/wholesalers/by-company?company=Cipla  → wholesalers by manufacturer
  GET    /api/wholesalers/for-medicine?name=Dolo    → full pipeline (M1 + M3)
  GET    /api/wholesalers/{id}                      → single wholesaler
  DELETE /api/wholesalers/{id}                      → remove wholesaler

Mounted in api/main.py under prefix /api/wholesalers
"""

from fastapi import APIRouter, HTTPException, Query
from modules.m3_wholesaler.crud import (
    add_wholesaler,
    get_all_wholesalers,
    get_wholesaler_by_id,
    get_wholesalers_by_company,
    delete_wholesaler,
)
from modules.m3_wholesaler.mapper import get_wholesalers_for_medicine
from modules.m3_wholesaler.models import (
    WholesalerAddRequest,
    WholesalerResult,
    WholesalerListResponse,
    MedicineWholesalerResponse,
)

router = APIRouter(prefix="/api/wholesalers", tags=["Wholesaler Mapping"])


@router.post("/add", response_model=WholesalerResult, status_code=201)
def add(data: WholesalerAddRequest):
    """
    Add a new wholesaler with their company list.
    Company names must match manufacturer names in the medicine database.
    Tip: Check data/processed/manufacturer_list.txt for exact names.
    """
    return add_wholesaler(data)


@router.get("/all", response_model=WholesalerListResponse)
def list_all():
    """List all wholesalers. Used by M7 dashboard wholesaler page."""
    return get_all_wholesalers()


@router.get("/by-company", response_model=list[WholesalerResult])
def by_company(
    company: str = Query(..., description="Manufacturer name (partial match works)")
):
    """
    Find wholesalers stocking a specific manufacturer.
    Partial, case-insensitive — 'Micro Labs' matches 'Micro Labs Ltd'.

    Examples:
      /api/wholesalers/by-company?company=Micro+Labs
      /api/wholesalers/by-company?company=Cipla
    """
    results = get_wholesalers_by_company(company)
    if not results:
        raise HTTPException(
            status_code=404,
            detail=f"No active wholesalers found for manufacturer '{company}'."
        )
    return results


@router.get("/for-medicine", response_model=MedicineWholesalerResponse)
def for_medicine(
    name: str = Query(..., description="Medicine name, salt, or partial name")
):
    """
    Full pipeline: medicine name → manufacturer (M1 AI search) → wholesalers.
    This is what M7 dashboard 'Find Wholesalers' button calls.
    M4 agent also calls this internally.

    Examples:
      /api/wholesalers/for-medicine?name=Azithral+500
      /api/wholesalers/for-medicine?name=azithromycin
    """
    return get_wholesalers_for_medicine(name)


@router.get("/{wholesaler_id}", response_model=WholesalerResult)
def get_one(wholesaler_id: int):
    """Get a single wholesaler by their database ID."""
    w = get_wholesaler_by_id(wholesaler_id)
    if not w:
        raise HTTPException(status_code=404, detail=f"Wholesaler id={wholesaler_id} not found")
    return w


@router.delete("/{wholesaler_id}")
def delete(wholesaler_id: int):
    """Remove a wholesaler from the system."""
    deleted = delete_wholesaler(wholesaler_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Wholesaler id={wholesaler_id} not found")
    return {"deleted": True, "wholesaler_id": wholesaler_id}
