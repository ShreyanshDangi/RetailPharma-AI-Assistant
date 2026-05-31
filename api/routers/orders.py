"""
api/routers/orders.py
=======================
FastAPI router for the Order Placer module (M5).

Endpoints:
  POST /api/orders/confirm/{order_request_id}  → confirm order + generate PDF
  GET  /api/orders/all                         → list all orders
  GET  /api/orders/{order_id}                  → get single order
  GET  /api/orders/download-pdf/{order_id}     → download the PDF
  PUT  /api/orders/{order_id}/status           → update status (delivered etc.)

TYPICAL FLOW AFTER M4:
  1. M4 agent finishes → status = "order_ready"
     winner_order_request_id is available in /api/agent/status/{session_id}
  2. You call POST /api/orders/confirm/{winner_order_request_id}
  3. System confirms order, generates PDF
  4. Download PDF via GET /api/orders/download-pdf/{order_id}

Mounted in api/main.py
"""

import os
from fastapi import APIRouter, HTTPException, Body
from fastapi.responses import FileResponse

from modules.m5_order.order_placer import (
    confirm_order,
    get_all_orders,
    get_order_by_id,
    update_order_status,
)
from modules.m5_order.models import (
    OrderConfirmRequest,
    OrderConfirmResponse,
    OrderItem,
    OrderListResponse,
)

router = APIRouter(prefix="/api/orders", tags=["Order Placer"])


# ── CONFIRM ORDER ─────────────────────────────────────────────

@router.post("/confirm/{order_request_id}", response_model=OrderConfirmResponse, status_code=201)
def confirm(
    order_request_id: int,
    data: OrderConfirmRequest = Body(default=OrderConfirmRequest()),
):
    """
    Confirm an order after M4 identifies the winning wholesaler.

    Use the `winner_order_request_id` from GET /api/agent/status/{session_id}
    as the {order_request_id} here.

    This will:
      1. Read the order details from the DB (medicine, price, wholesaler)
      2. Save a confirmed order record
      3. Generate a PDF purchase order
      4. Return the order details with a PDF download URL

    Example:
      POST /api/orders/confirm/7
      (no body needed — price comes from the wholesaler reply)

      Or with overrides:
      POST /api/orders/confirm/7
      {"override_price": 95.0, "notes": "Negotiated price"}
    """
    try:
        return confirm_order(order_request_id, data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Order confirmation failed: {str(e)}")


# ── LIST ALL ORDERS ───────────────────────────────────────────

@router.get("/all", response_model=OrderListResponse)
def list_all():
    """
    List all confirmed orders, newest first.
    Used by M7 dashboard Order History page.
    """
    return get_all_orders()


# ── DOWNLOAD PDF ──────────────────────────────────────────────

@router.get("/download-pdf/{order_id}")
def download_pdf(order_id: int):
    """
    Download the PDF purchase order for a confirmed order.

    Example:
      GET /api/orders/download-pdf/1
      → returns order_1.pdf as a file download
    """
    order = get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail=f"Order id={order_id} not found")

    if not order.pdf_path or not os.path.exists(order.pdf_path):
        raise HTTPException(
            status_code=404,
            detail=f"PDF not found for order {order_id}. "
                   f"Try confirming the order again via POST /api/orders/confirm/{order.order_request_id}"
        )

    return FileResponse(
        path         = order.pdf_path,
        filename     = f"PharmAI_Order_{order_id}_{order.medicine_name.replace(' ', '_')}.pdf",
        media_type   = "application/pdf",
    )


# ── GET SINGLE ORDER ──────────────────────────────────────────

@router.get("/{order_id}", response_model=OrderItem)
def get_one(order_id: int):
    """Get a single order by its database ID."""
    order = get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail=f"Order id={order_id} not found")
    return order


# ── UPDATE STATUS ─────────────────────────────────────────────

@router.put("/{order_id}/status", response_model=OrderItem)
def update_status(
    order_id:   int,
    new_status: str = Body(..., embed=True,
                           description="New status: confirmed | delivered | cancelled"),
):
    """
    Update an order's status.
    Use this to mark an order as 'delivered' once you receive the medicines.

    Example:
      PUT /api/orders/1/status
      {"new_status": "delivered"}
    """
    allowed = {"confirmed", "delivered", "cancelled"}
    if new_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{new_status}'. Must be one of: {allowed}"
        )

    order = update_order_status(order_id, new_status)
    if not order:
        raise HTTPException(status_code=404, detail=f"Order id={order_id} not found")
    return order
