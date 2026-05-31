"""
api/routers/inventory.py
==========================
FastAPI router for the Retailer Inventory module (M2).

Endpoints:
  POST   /api/inventory/add              → add a medicine to your stock
  GET    /api/inventory/all              → list all medicines in stock
  GET    /api/inventory/search?name=dolo → search your stock by name
  GET    /api/inventory/{id}             → get one medicine by ID
  PUT    /api/inventory/{id}             → update a medicine (any fields)
  DELETE /api/inventory/{id}             → remove a medicine
  GET    /api/inventory/check?name=dolo  → stock check (used by M4, M6)
  GET    /api/inventory/expiry-alerts    → medicines expiring soon
  GET    /api/inventory/alerts           → combined expiry + low stock summary

Mounted in api/main.py under prefix /api/inventory
"""

from fastapi import APIRouter, HTTPException, Query
from modules.m2_inventory.crud import (
    add_medicine,
    get_all_medicines,
    search_medicines,
    get_medicine_by_id,
    update_medicine,
    delete_medicine,
    check_stock,
    get_expiry_alerts,
)
from modules.m2_inventory.alerts import get_all_alerts_summary
from modules.m2_inventory.models import (
    InventoryAddRequest,
    InventoryUpdateRequest,
    InventoryItem,
    InventoryListResponse,
    InventorySearchResponse,
    StockCheckResult,
    ExpiryAlertsResponse,
)

router = APIRouter(prefix="/api/inventory", tags=["Retailer Inventory"])


# ── ADD ──────────────────────────────────────────────────────

@router.post("/add", response_model=InventoryItem, status_code=201)
def add(data: InventoryAddRequest):
    """
    Add a new medicine to your shop inventory.

    Example body:
      {
        "medicine_name": "Dolo 650 Tablet",
        "salt_composition": "Paracetamol (650mg)",
        "manufacturer": "Micro Labs Ltd",
        "quantity": 50,
        "expiry_date": "2026-12-31",
        "purchase_price": 22.0,
        "selling_price": 28.0
      }
    """
    return add_medicine(data)


# ── LIST ALL ─────────────────────────────────────────────────

@router.get("/all", response_model=InventoryListResponse)
def list_all():
    """
    Return all medicines in your inventory, sorted by name.
    Used by M7 dashboard Inventory page.
    """
    return get_all_medicines()


# ── SEARCH ───────────────────────────────────────────────────

@router.get("/search", response_model=InventorySearchResponse)
def search(
    name: str = Query(..., min_length=1, description="Partial medicine name to search")
):
    """
    Search your inventory by medicine name (partial match).

    Examples:
      /api/inventory/search?name=dolo
      /api/inventory/search?name=paracetamol
      /api/inventory/search?name=pan
    """
    return search_medicines(name)


# ── STOCK CHECK (used by M4 agent and M6 prescription) ───────

@router.get("/check", response_model=StockCheckResult)
def check(
    name: str = Query(..., description="Medicine name to check stock for")
):
    """
    Check if a medicine is in stock.
    Returns found=True only if quantity > 0 AND not expired.

    This endpoint is called by:
      - M4 agent (before triggering ordering)
      - M6 prescription reader (for each medicine on prescription)
      - M7 dashboard Search page ("Check My Stock" button)

    Examples:
      /api/inventory/check?name=Dolo+650
      /api/inventory/check?name=azithromycin
    """
    return check_stock(name)


# ── EXPIRY ALERTS ─────────────────────────────────────────────

@router.get("/expiry-alerts", response_model=ExpiryAlertsResponse)
def expiry_alerts(
    days: int = Query(30, ge=1, le=365, description="Days ahead to check for expiry")
):
    """
    Returns medicines expiring within the next N days (default 30).
    Also includes already-expired medicines.

    Used by M7 dashboard warning bar and M8 notifications.

    Examples:
      /api/inventory/expiry-alerts
      /api/inventory/expiry-alerts?days=60
    """
    return get_expiry_alerts(days=days)


# ── COMBINED ALERTS SUMMARY ───────────────────────────────────

@router.get("/alerts")
def alerts_summary():
    """
    Combined summary of expiry alerts + low stock alerts.
    Used by M7 dashboard header and M8 daily notifications.

    Returns:
      {
        "expiry":    { total, already_expired, expiring_soon, message },
        "low_stock": { total, message },
        "has_alerts": true/false
      }
    """
    return get_all_alerts_summary()


# ── GET BY ID ─────────────────────────────────────────────────

@router.get("/{medicine_id}", response_model=InventoryItem)
def get_one(medicine_id: int):
    """Get a single inventory item by its database ID."""
    item = get_medicine_by_id(medicine_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Medicine id={medicine_id} not found")
    return item


# ── UPDATE ───────────────────────────────────────────────────

@router.put("/{medicine_id}", response_model=InventoryItem)
def update(medicine_id: int, data: InventoryUpdateRequest):
    """
    Update any fields of an inventory item.
    Only send the fields you want to change.

    Example — update quantity only:
      PUT /api/inventory/1
      { "quantity": 75 }

    Example — update price and expiry:
      PUT /api/inventory/1
      { "purchase_price": 24.0, "expiry_date": "2027-06-30" }
    """
    item = update_medicine(medicine_id, data)
    if not item:
        raise HTTPException(status_code=404, detail=f"Medicine id={medicine_id} not found")
    return item


# ── DELETE ───────────────────────────────────────────────────

@router.delete("/{medicine_id}")
def delete(medicine_id: int):
    """
    Remove a medicine from your inventory.
    This is permanent — use with care.
    """
    deleted = delete_medicine(medicine_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Medicine id={medicine_id} not found")
    return {"deleted": True, "medicine_id": medicine_id}
