"""
modules/m2_inventory/models.py
================================
Pydantic schemas for the Retailer Inventory module.

Used by:
  - M2 crud.py        (validates input/output)
  - M4 agent nodes    (reads StockCheckResult)
  - M6 checker.py     (reads StockCheckResult)
  - API routers/inventory.py (HTTP request/response models)
"""

from pydantic import BaseModel, Field
from typing import Optional


# ─────────────────────────────────────────────────────────────
# INPUT MODELS — what you send TO the API
# ─────────────────────────────────────────────────────────────

class InventoryAddRequest(BaseModel):
    """
    Body for POST /api/inventory/add
    Fill this when adding a new medicine to your shop stock.
    """
    medicine_name:    str   = Field(...,  description="Brand name as on the strip")
    salt_composition: str   = Field("",  description="Active ingredient e.g. Paracetamol 650mg")
    manufacturer:     str   = Field("",  description="Company name — must match ChromaDB for M3 to work")
    quantity:         int   = Field(...,  ge=0, description="Current stock count")
    expiry_date:      str   = Field(...,  description="ISO date YYYY-MM-DD e.g. 2026-12-31")
    purchase_price:   float = Field(...,  ge=0, description="Price you paid per strip/unit in INR")
    selling_price:    float = Field(...,  ge=0, description="Price you sell at per strip/unit in INR")

    model_config = {
        "json_schema_extra": {
            "example": {
                "medicine_name":    "Dolo 650 Tablet",
                "salt_composition": "Paracetamol (650mg)",
                "manufacturer":     "Micro Labs Ltd",
                "quantity":         50,
                "expiry_date":      "2026-12-31",
                "purchase_price":   22.0,
                "selling_price":    28.0,
            }
        }
    }


class InventoryUpdateRequest(BaseModel):
    """
    Body for PUT /api/inventory/{id}
    All fields are optional — send only what you want to change.
    """
    medicine_name:    Optional[str]   = None
    salt_composition: Optional[str]   = None
    manufacturer:     Optional[str]   = None
    quantity:         Optional[int]   = Field(None, ge=0)
    expiry_date:      Optional[str]   = None
    purchase_price:   Optional[float] = Field(None, ge=0)
    selling_price:    Optional[float] = Field(None, ge=0)


# ─────────────────────────────────────────────────────────────
# OUTPUT MODELS — what the API returns
# ─────────────────────────────────────────────────────────────

class InventoryItem(BaseModel):
    """
    A single medicine in the retailer's inventory.
    Returned by search, list-all, and add endpoints.
    """
    id:               int
    medicine_name:    str
    salt_composition: str
    manufacturer:     str
    quantity:         int
    expiry_date:      str
    purchase_price:   float
    selling_price:    float
    created_at:       str
    updated_at:       str

    # Computed helper fields (not stored in DB, added by crud.py)
    is_expired:       bool = False    # True if expiry_date < today
    expires_in_days:  int  = 999      # days until expiry (negative = already expired)
    is_low_stock:     bool = False    # True if quantity <= LOW_STOCK_THRESHOLD (10)


class InventoryListResponse(BaseModel):
    """Returned by GET /api/inventory/all"""
    items: list[InventoryItem]
    total: int


class InventorySearchResponse(BaseModel):
    """Returned by GET /api/inventory/search?name=dolo"""
    query:   str
    results: list[InventoryItem]
    total:   int


# ─────────────────────────────────────────────────────────────
# STOCK CHECK — the most important output, used by M4 and M6
# ─────────────────────────────────────────────────────────────

class StockCheckResult(BaseModel):
    """
    Result of check_stock() — called by M4 agent and M6 prescription checker.

    M4 reads `found` to decide whether to order or not.
    M6 reads `found` and `quantity` to show green/red on the prescription page.

    Example:
        result = check_stock("Dolo 650")
        if result.found:
            print(f"In stock: {result.quantity} units")
        else:
            print("Not in stock — will trigger ordering")
    """
    medicine_name: str
    found:         bool   # True = you have it in stock with qty > 0
    quantity:      int    # 0 if not found
    medicine_id:   int    # DB row id, 0 if not found
    expiry_date:   str    # "" if not found
    is_expired:    bool   # True if found but already expired


class ExpiryAlertItem(BaseModel):
    """
    A single medicine in the expiry alert list.
    Returned by get_expiry_alerts() — used by M7 dashboard and M8 notifications.
    """
    id:              int
    medicine_name:   str
    quantity:        int
    expiry_date:     str
    expires_in_days: int   # negative means already expired


class ExpiryAlertsResponse(BaseModel):
    """Returned by GET /api/inventory/expiry-alerts"""
    alerts:              list[ExpiryAlertItem]
    total:               int
    already_expired:     int
    expiring_this_month: int
