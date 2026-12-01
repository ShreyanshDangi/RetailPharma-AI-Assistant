"""
modules/m5_order/order_placer.py
===================================
Core order placement logic for M5.

Two responsibilities:
  1. Confirm an order — read winner data from M4's order_requests table,
     save a confirmed order to the orders table, generate PDF.
  2. Query order history — list all orders, get one by ID, update status.

Public functions:
  confirm_order(order_request_id, overrides)  → OrderConfirmResponse
  get_all_orders()                            → OrderListResponse
  get_order_by_id(order_id)                  → OrderItem | None
  update_order_status(order_id, status)       → OrderItem | None

Called by:
  - api/routers/orders.py  (HTTP endpoints)
  - M8 notifications       (reads order details for WhatsApp message)
"""

import sqlite3
import os
from datetime import datetime, date
from dotenv import load_dotenv

from modules.m5_order.models import (
    OrderConfirmRequest,
    OrderConfirmResponse,
    OrderItem,
    OrderListResponse,
    PDFOrderData,
)
from modules.m5_order.pdf_generator import generate_purchase_order_pdf

load_dotenv()

DB_PATH        = os.getenv("DATABASE_PATH", "database/inventory.db")
SHOP_NAME      = os.getenv("SHOP_NAME",      "Fictional MediCare Pharmacy")
SHOP_ADDRESS   = os.getenv("SHOP_ADDRESS",   "Plot 42, Sector 9, Fictional Zone, New Delhi 110099")
SHOP_PHONE     = os.getenv("SHOP_PHONE",     "+91 99999 00000")
SHOP_LICENSE   = os.getenv("SHOP_LICENSE_NO", "DL-DEMO-2026-99999")


# ─────────────────────────────────────────────────────────────
# DB HELPERS
# ─────────────────────────────────────────────────────────────

_orders_schema_checked = False


def _get_conn() -> sqlite3.Connection:
    global _orders_schema_checked
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    if not _orders_schema_checked:
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(orders)").fetchall()]
        if cols and "notes" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN notes TEXT DEFAULT ''")
            conn.commit()
        _orders_schema_checked = True
    return conn


def _row_to_order_item(row: sqlite3.Row, wholesaler_name: str = "",
                        wholesaler_address: str = "") -> OrderItem:
    pdf_path  = row["pdf_path"] or ""
    pdf_exists = os.path.exists(pdf_path) if pdf_path else False

    return OrderItem(
        id                 = row["id"],
        order_request_id   = row["order_request_id"],
        session_id         = row["session_id"] or "",
        wholesaler_id      = row["wholesaler_id"],
        wholesaler_name    = wholesaler_name,
        wholesaler_address = wholesaler_address,
        medicine_name      = row["medicine_name"],
        quantity           = row["quantity"],
        price_per_unit     = row["price_per_unit"],
        total_amount       = row["total_amount"],
        status             = row["status"] or "confirmed",
        pdf_path           = pdf_path,
        pdf_available      = pdf_exists,
        notes              = row["notes"] or "",
        created_at         = row["created_at"] or "",
        delivered_at       = row["delivered_at"] or "",
    )


# ─────────────────────────────────────────────────────────────
# CONFIRM ORDER — the main M5 function
# ─────────────────────────────────────────────────────────────

def confirm_order(
    order_request_id: int,
    overrides: OrderConfirmRequest | None = None,
) -> OrderConfirmResponse:
    """
    Confirm an order after M4 flags the first responder.

    Steps:
      1. Read the order_request row (has medicine, quantity, session_id)
      2. Read the wholesaler_reply row (has price, wholesaler_id)
      3. Read the wholesaler row (has name, address, phone)
      4. Save a row to the orders table
      5. Generate a PDF purchase order
      6. Return OrderConfirmResponse with PDF URL

    Args:
        order_request_id: The ID from order_requests table (from M4)
        overrides:        Optional price/quantity overrides

    Returns:
        OrderConfirmResponse with all order details and PDF URL

    Called by:
        POST /api/orders/confirm/{order_request_id}
    """
    conn = _get_conn()
    cur  = conn.cursor()

    # ── Step 1: Read order_request ────────────────────────────
    cur.execute("SELECT * FROM order_requests WHERE id = ?", (order_request_id,))
    req = cur.fetchone()
    if not req:
        conn.close()
        raise ValueError(f"order_request id={order_request_id} not found. "
                         f"Make sure M4 agent ran first.")

    medicine_name = req["medicine_name"]
    quantity      = req["quantity"]
    session_id    = req["session_id"] or ""
    wholesaler_id = req["wholesaler_id"]

    # ── Step 2: Read wholesaler_reply (for price) ─────────────
    cur.execute(
        """
        SELECT * FROM wholesaler_replies
        WHERE order_request_id = ? AND available = 1
        ORDER BY replied_at ASC
        LIMIT 1
        """,
        (order_request_id,),
    )
    reply = cur.fetchone()

    # Determine price (from reply, override, or 0)
    if overrides and overrides.override_price is not None:
        price_per_unit = overrides.override_price
    elif reply:
        price_per_unit = reply["price"] or 0.0
    else:
        price_per_unit = 0.0

    if overrides and overrides.override_quantity is not None:
        quantity = overrides.override_quantity

    total_amount = round(price_per_unit * quantity, 2)
    notes        = (overrides.notes if overrides else "") or ""

    # ── Step 3: Read wholesaler details ───────────────────────
    cur.execute("SELECT * FROM wholesalers WHERE id = ?", (wholesaler_id,))
    wholesaler = cur.fetchone()
    if not wholesaler:
        conn.close()
        raise ValueError(f"Wholesaler id={wholesaler_id} not found.")

    wholesaler_name    = wholesaler["name"]
    wholesaler_address = wholesaler["address"] or ""
    wholesaler_phone   = wholesaler["whatsapp_number"] or ""

    # ── Also get salt from inventory if available ─────────────
    cur.execute(
        "SELECT salt_composition FROM inventory WHERE LOWER(medicine_name) LIKE LOWER(?) LIMIT 1",
        (f"%{medicine_name}%",),
    )
    inv_row = cur.fetchone()
    salt_composition = inv_row["salt_composition"] if inv_row else ""

    # ── Step 4: Save to orders table ─────────────────────────
    now = datetime.now().isoformat(sep=" ", timespec="seconds")

    cur.execute(
        """
        INSERT INTO orders
            (order_request_id, session_id, wholesaler_id, medicine_name,
             quantity, price_per_unit, total_amount, status, pdf_path, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'confirmed', '', ?, ?)
        """,
        (
            order_request_id, session_id, wholesaler_id, medicine_name,
            quantity, price_per_unit, total_amount, notes, now,
        ),
    )
    order_id = cur.lastrowid
    conn.commit()

    # ── Step 5: Generate PDF ──────────────────────────────────
    pdf_data = PDFOrderData(
        order_id           = order_id,
        order_date         = date.today().strftime("%d %B %Y"),
        shop_name          = SHOP_NAME,
        shop_address       = SHOP_ADDRESS,
        shop_phone         = SHOP_PHONE,
        shop_license_no    = SHOP_LICENSE,
        medicine_name      = medicine_name,
        salt_composition   = salt_composition,
        quantity           = quantity,
        price_per_unit     = price_per_unit,
        total_amount       = total_amount,
        wholesaler_name    = wholesaler_name,
        wholesaler_address = wholesaler_address,
        wholesaler_phone   = wholesaler_phone,
        notes              = notes,
    )

    pdf_path = generate_purchase_order_pdf(pdf_data)

    # Update the orders row with the PDF path
    cur.execute("UPDATE orders SET pdf_path = ? WHERE id = ?", (pdf_path, order_id))

    # Also update the order_request status to 'ordered'
    cur.execute(
        "UPDATE order_requests SET status = 'ordered', confirmed_at = ? WHERE id = ?",
        (now, order_request_id),
    )
    conn.commit()
    conn.close()

    print(f"[M5] Order #{order_id} confirmed. PDF: {pdf_path}")
    
    from modules.m8_notifications.notification_hooks import fire_order_confirmed
    fire_order_confirmed(order_id, medicine_name, wholesaler_name, total_amount)

    return OrderConfirmResponse(
        order_id         = order_id,
        order_request_id = order_request_id,
        medicine_name    = medicine_name,
        quantity         = quantity,
        price_per_unit   = price_per_unit,
        total_amount     = total_amount,
        wholesaler_name  = wholesaler_name,
        status           = "confirmed",
        pdf_url          = f"/api/orders/download-pdf/{order_id}",
        message          = (
            f"Order #{order_id} confirmed with {wholesaler_name}. "
            f"Total: Rs {total_amount:.2f}. PDF ready to download."
        ),
    )


# ─────────────────────────────────────────────────────────────
# READ ALL ORDERS
# ─────────────────────────────────────────────────────────────

def get_all_orders() -> OrderListResponse:
    """
    Return all confirmed orders, newest first.
    Called by GET /api/orders/all and M7 order history page.
    """
    conn = _get_conn()
    cur  = conn.cursor()

    cur.execute(
        """
        SELECT o.*, w.name as wholesaler_name, w.address as wholesaler_address
        FROM orders o
        LEFT JOIN wholesalers w ON o.wholesaler_id = w.id
        ORDER BY o.created_at DESC
        """
    )
    rows   = cur.fetchall()
    conn.close()

    items = [
        _row_to_order_item(r, r["wholesaler_name"] or "", r["wholesaler_address"] or "")
        for r in rows
    ]
    total_amount = sum(i.total_amount for i in items)

    return OrderListResponse(
        orders=items, total=len(items), total_amount_all=round(total_amount, 2)
    )


# ─────────────────────────────────────────────────────────────
# READ ONE ORDER
# ─────────────────────────────────────────────────────────────

def get_order_by_id(order_id: int) -> OrderItem | None:
    """Get a single order by its DB ID."""
    conn = _get_conn()
    cur  = conn.cursor()

    cur.execute(
        """
        SELECT o.*, w.name as wholesaler_name, w.address as wholesaler_address
        FROM orders o
        LEFT JOIN wholesalers w ON o.wholesaler_id = w.id
        WHERE o.id = ?
        """,
        (order_id,),
    )
    row = cur.fetchone()
    conn.close()

    if not row:
        return None
    return _row_to_order_item(row, row["wholesaler_name"] or "", row["wholesaler_address"] or "")


# ─────────────────────────────────────────────────────────────
# UPDATE ORDER STATUS
# ─────────────────────────────────────────────────────────────

def update_order_status(order_id: int, new_status: str) -> OrderItem | None:
    """
    Update order status (e.g. confirmed → delivered).
    Called by PUT /api/orders/{id}/status
    """
    now  = datetime.now().isoformat(sep=" ", timespec="seconds")
    conn = _get_conn()
    cur  = conn.cursor()

    delivered_at = now if new_status == "delivered" else None

    cur.execute(
        "UPDATE orders SET status = ?, delivered_at = COALESCE(?, delivered_at) WHERE id = ?",
        (new_status, delivered_at, order_id),
    )
    conn.commit()
    conn.close()

    return get_order_by_id(order_id)


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("── M5 Order Placer test ───────────────────────────────")

    orders = get_all_orders()
    print(f"\nTotal orders: {orders.total}")

    if orders.total == 0:
        print("No orders yet. Run the M4 agent first, then call confirm_order().")
        print("\nTo test PDF generation independently:")
        print("  python -m modules.m5_order.pdf_generator")
    else:
        for o in orders.orders:
            print(f"  [{o.id}] {o.medicine_name} | qty:{o.quantity} | "
                  f"Rs{o.total_amount} | {o.wholesaler_name} | {o.status}")
            print(f"       PDF: {o.pdf_path} | exists: {o.pdf_available}")
