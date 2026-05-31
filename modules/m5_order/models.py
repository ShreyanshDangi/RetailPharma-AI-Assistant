"""
modules/m5_order/models.py
============================
Pydantic schemas for the Order Placer module.

Used by:
  - M5 order_placer.py   (DB operations and business logic)
  - M5 pdf_generator.py  (PDF data input)
  - M7 dashboard         (order history table + PDF download)
  - M8 notifications     (order confirmed trigger)
  - API routers/orders.py (HTTP request/response models)
"""

from pydantic import BaseModel, Field
from typing import Optional


# ─────────────────────────────────────────────────────────────
# CONFIRM ORDER REQUEST — body for POST /api/orders/confirm/{id}
# ─────────────────────────────────────────────────────────────

class OrderConfirmRequest(BaseModel):
    """
    Optional body for POST /api/orders/confirm/{order_request_id}

    In normal flow (after M4 runs), price and wholesaler are already
    known from the winner data. You can optionally override them here.
    If not provided, the system reads from the order_requests + replies tables.
    """
    override_price:    Optional[float] = Field(None, description="Override price per unit if needed")
    override_quantity: Optional[int]   = Field(None, description="Override quantity if needed")
    notes:             Optional[str]   = Field("",   description="Any notes to add to the order")

    model_config = {
        "json_schema_extra": {
            "example": {
                "override_price":    None,
                "override_quantity": None,
                "notes":             "Urgent order — needed by evening",
            }
        }
    }


# ─────────────────────────────────────────────────────────────
# ORDER — the confirmed order stored in the DB
# ─────────────────────────────────────────────────────────────

class OrderItem(BaseModel):
    """
    A single confirmed order.
    Returned by list/get endpoints and used by M7 order history page.
    """
    id:               int
    order_request_id: int
    session_id:       str
    wholesaler_id:    int
    wholesaler_name:  str    # joined from wholesalers table
    wholesaler_address: str
    medicine_name:    str
    quantity:         int
    price_per_unit:   float
    total_amount:     float
    status:           str    # confirmed | delivered | cancelled
    pdf_path:         str    # relative path to the PDF file
    pdf_available:    bool   # True if PDF file exists on disk
    notes:            str
    created_at:       str
    delivered_at:     str


class OrderListResponse(BaseModel):
    """Returned by GET /api/orders/all"""
    orders: list[OrderItem]
    total:  int
    total_amount_all: float  # sum of all order totals


class OrderConfirmResponse(BaseModel):
    """
    Returned after successfully confirming an order.
    Contains the order details + PDF download URL.
    """
    order_id:         int
    order_request_id: int
    medicine_name:    str
    quantity:         int
    price_per_unit:   float
    total_amount:     float
    wholesaler_name:  str
    status:           str
    pdf_url:          str    # URL to download the PDF
    message:          str


# ─────────────────────────────────────────────────────────────
# PDF DATA — input to pdf_generator.py
# ─────────────────────────────────────────────────────────────

class PDFOrderData(BaseModel):
    """
    All data needed to generate a PDF purchase order.
    Populated by order_placer.py before calling pdf_generator.py
    """
    order_id:          int
    order_date:        str    # formatted date string e.g. "17 May 2026"
    shop_name:         str    # from .env SHOP_NAME
    shop_address:      str    # from .env SHOP_ADDRESS
    shop_phone:        str    # from .env SHOP_PHONE
    shop_license_no:   str    # from .env SHOP_LICENSE_NO
    medicine_name:     str
    salt_composition:  str
    quantity:          int
    price_per_unit:    float
    total_amount:      float
    wholesaler_name:   str
    wholesaler_address: str
    wholesaler_phone:  str
    notes:             str
