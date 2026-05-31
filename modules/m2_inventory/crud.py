"""
modules/m2_inventory/crud.py
==============================
All database operations for the retailer inventory.

This file is imported by:
  - api/routers/inventory.py     (HTTP endpoints)
  - modules/m4_agent/nodes.py    (check_stock before ordering)
  - modules/m6_prescription/checker.py (check_stock for each prescription medicine)

Public functions:
  add_medicine(data)             → InventoryItem
  get_all_medicines()            → list[InventoryItem]
  search_medicines(name)         → list[InventoryItem]
  get_medicine_by_id(id)         → InventoryItem | None
  update_medicine(id, data)      → InventoryItem | None
  delete_medicine(id)            → bool
  check_stock(medicine_name)     → StockCheckResult   ← used by M4 and M6
  get_expiry_alerts(days)        → ExpiryAlertsResponse
"""

import sqlite3
import os
from datetime import datetime, date, timedelta
from dotenv import load_dotenv
from modules.m2_inventory.models import (
    InventoryItem,
    InventoryAddRequest,
    InventoryUpdateRequest,
    InventoryListResponse,
    InventorySearchResponse,
    StockCheckResult,
    ExpiryAlertItem,
    ExpiryAlertsResponse,
)

load_dotenv()

DB_PATH          = os.getenv("DATABASE_PATH", "database/inventory.db")
LOW_STOCK_THRESHOLD = 10   # quantity at or below this → is_low_stock = True


# ─────────────────────────────────────────────────────────────
# DB CONNECTION HELPER
# ─────────────────────────────────────────────────────────────

def _get_conn() -> sqlite3.Connection:
    """Open a SQLite connection with row_factory so rows act like dicts."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ─────────────────────────────────────────────────────────────
# ROW → MODEL HELPER
# ─────────────────────────────────────────────────────────────

def _row_to_item(row: sqlite3.Row) -> InventoryItem:
    """Convert a DB row to an InventoryItem, computing helper fields."""
    today = date.today()
    try:
        exp_date = date.fromisoformat(row["expiry_date"])
        expires_in_days = (exp_date - today).days
        is_expired = expires_in_days < 0
    except (ValueError, TypeError):
        expires_in_days = 999
        is_expired = False

    return InventoryItem(
        id               = row["id"],
        medicine_name    = row["medicine_name"],
        salt_composition = row["salt_composition"] or "",
        manufacturer     = row["manufacturer"] or "",
        quantity         = row["quantity"],
        expiry_date      = row["expiry_date"],
        purchase_price   = row["purchase_price"],
        selling_price    = row["selling_price"],
        created_at       = row["created_at"] or "",
        updated_at       = row["updated_at"] or "",
        is_expired       = is_expired,
        expires_in_days  = expires_in_days,
        is_low_stock     = row["quantity"] <= LOW_STOCK_THRESHOLD,
    )


# ─────────────────────────────────────────────────────────────
# CREATE
# ─────────────────────────────────────────────────────────────

def add_medicine(data: InventoryAddRequest) -> InventoryItem:
    """
    Add a new medicine to your shop inventory.
    Called by POST /api/inventory/add
    """
    now  = datetime.now().isoformat(sep=" ", timespec="seconds")
    conn = _get_conn()
    cur  = conn.cursor()

    cur.execute(
        """
        INSERT INTO inventory
            (medicine_name, salt_composition, manufacturer, quantity,
             expiry_date, purchase_price, selling_price, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data.medicine_name,
            data.salt_composition,
            data.manufacturer,
            data.quantity,
            data.expiry_date,
            data.purchase_price,
            data.selling_price,
            now,
            now,
        ),
    )
    new_id = cur.lastrowid
    conn.commit()

    cur.execute("SELECT * FROM inventory WHERE id = ?", (new_id,))
    row = cur.fetchone()
    conn.close()
    return _row_to_item(row)


# ─────────────────────────────────────────────────────────────
# READ — all
# ─────────────────────────────────────────────────────────────

def get_all_medicines() -> InventoryListResponse:
    """
    Return every medicine in your inventory, sorted by name.
    Called by GET /api/inventory/all
    """
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute("SELECT * FROM inventory ORDER BY medicine_name ASC")
    rows  = cur.fetchall()
    conn.close()

    items = [_row_to_item(r) for r in rows]
    return InventoryListResponse(items=items, total=len(items))


# ─────────────────────────────────────────────────────────────
# READ — search by name
# ─────────────────────────────────────────────────────────────

def search_medicines(name: str) -> InventorySearchResponse:
    """
    Search your inventory by medicine name (partial, case-insensitive).
    Called by GET /api/inventory/search?name=dolo
    Also used internally by check_stock().
    """
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute(
        "SELECT * FROM inventory WHERE medicine_name LIKE ? ORDER BY medicine_name",
        (f"%{name}%",),
    )
    rows  = cur.fetchall()
    conn.close()

    items = [_row_to_item(r) for r in rows]
    return InventorySearchResponse(query=name, results=items, total=len(items))


# ─────────────────────────────────────────────────────────────
# READ — single by ID
# ─────────────────────────────────────────────────────────────

def get_medicine_by_id(medicine_id: int) -> InventoryItem | None:
    """
    Fetch one inventory item by its DB id.
    Called by PUT and DELETE endpoints.
    """
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute("SELECT * FROM inventory WHERE id = ?", (medicine_id,))
    row  = cur.fetchone()
    conn.close()
    return _row_to_item(row) if row else None


# ─────────────────────────────────────────────────────────────
# UPDATE
# ─────────────────────────────────────────────────────────────

def update_medicine(medicine_id: int, data: InventoryUpdateRequest) -> InventoryItem | None:
    """
    Update any fields of an inventory item (only fields provided are changed).
    Called by PUT /api/inventory/{id}
    """
    # Build SET clause dynamically from non-None fields only
    fields = data.model_dump(exclude_none=True)
    if not fields:
        return get_medicine_by_id(medicine_id)  # nothing to update

    fields["updated_at"] = datetime.now().isoformat(sep=" ", timespec="seconds")

    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values     = list(fields.values()) + [medicine_id]

    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute(f"UPDATE inventory SET {set_clause} WHERE id = ?", values)
    conn.commit()

    cur.execute("SELECT * FROM inventory WHERE id = ?", (medicine_id,))
    row = cur.fetchone()
    conn.close()
    return _row_to_item(row) if row else None


# ─────────────────────────────────────────────────────────────
# DELETE
# ─────────────────────────────────────────────────────────────

def delete_medicine(medicine_id: int) -> bool:
    """
    Remove a medicine from inventory.
    Called by DELETE /api/inventory/{id}
    Returns True if deleted, False if not found.
    """
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute("DELETE FROM inventory WHERE id = ?", (medicine_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


# ─────────────────────────────────────────────────────────────
# CHECK STOCK — most important function, called by M4 and M6
# ─────────────────────────────────────────────────────────────

def check_stock(medicine_name: str) -> StockCheckResult:
    """
    Check if a medicine is available in your shop's inventory.

    Search strategy:
      1. Exact match (case-insensitive) — fastest
      2. Partial match — catches "Dolo" when stock has "Dolo 650 Tablet"
      Takes the best match (highest quantity) if multiple partial matches.

    Returns StockCheckResult with found=True only if:
      - Medicine exists in inventory
      - quantity > 0
      - NOT expired

    Called by:
      - modules/m4_agent/nodes.py  → check_stock_node
      - modules/m6_prescription/checker.py → for each medicine on prescription

    Example:
        result = check_stock("Dolo 650")
        # StockCheckResult(found=True, quantity=50, medicine_id=1, ...)

        result = check_stock("Azithral 500")
        # StockCheckResult(found=False, quantity=0, medicine_id=0, ...)
    """
    conn = _get_conn()
    cur  = conn.cursor()

    # Step 1 — exact match first
    cur.execute(
        "SELECT * FROM inventory WHERE LOWER(medicine_name) = LOWER(?) ORDER BY quantity DESC LIMIT 1",
        (medicine_name,),
    )
    row = cur.fetchone()

    # Step 2 — partial match if no exact
    if not row:
        cur.execute(
            "SELECT * FROM inventory WHERE LOWER(medicine_name) LIKE LOWER(?) ORDER BY quantity DESC LIMIT 1",
            (f"%{medicine_name}%",),
        )
        row = cur.fetchone()

    conn.close()

    if not row:
        return StockCheckResult(
            medicine_name = medicine_name,
            found         = False,
            quantity      = 0,
            medicine_id   = 0,
            expiry_date   = "",
            is_expired    = False,
        )

    # Check expiry
    try:
        exp_date   = date.fromisoformat(row["expiry_date"])
        is_expired = exp_date < date.today()
    except (ValueError, TypeError):
        is_expired = False

    # found=True only if quantity > 0 and not expired
    is_found = row["quantity"] > 0 and not is_expired

    return StockCheckResult(
        medicine_name = medicine_name,
        found         = is_found,
        quantity      = row["quantity"],
        medicine_id   = row["id"],
        expiry_date   = row["expiry_date"],
        is_expired    = is_expired,
    )


# ─────────────────────────────────────────────────────────────
# EXPIRY ALERTS — used by M7 dashboard and M8 notifications
# ─────────────────────────────────────────────────────────────

def get_expiry_alerts(days: int = 30) -> ExpiryAlertsResponse:
    """
    Return all medicines expiring within the next `days` days
    (default 30 days). Also includes already-expired medicines.

    Called by:
      - GET /api/inventory/expiry-alerts
      - modules/m8_notifications/alerts.py → daily expiry alert
      - M7 dashboard top warning bar
    """
    today    = date.today()
    cutoff   = today + timedelta(days=days)

    conn = _get_conn()
    cur  = conn.cursor()

    # Get everything expiring before or on the cutoff date
    cur.execute(
        """
        SELECT * FROM inventory
        WHERE expiry_date <= ?
        ORDER BY expiry_date ASC
        """,
        (cutoff.isoformat(),),
    )
    rows = cur.fetchall()
    conn.close()

    alerts            = []
    already_expired   = 0
    expiring_this_month = 0

    for row in rows:
        try:
            exp_date        = date.fromisoformat(row["expiry_date"])
            expires_in_days = (exp_date - today).days
        except (ValueError, TypeError):
            expires_in_days = 0

        if expires_in_days < 0:
            already_expired += 1
        if 0 <= expires_in_days <= 30:
            expiring_this_month += 1

        alerts.append(ExpiryAlertItem(
            id              = row["id"],
            medicine_name   = row["medicine_name"],
            quantity        = row["quantity"],
            expiry_date     = row["expiry_date"],
            expires_in_days = expires_in_days,
        ))

    return ExpiryAlertsResponse(
        alerts               = alerts,
        total                = len(alerts),
        already_expired      = already_expired,
        expiring_this_month  = expiring_this_month,
    )


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("── M2 Inventory CRUD test ─────────────────────────────")

    # List all
    resp = get_all_medicines()
    print(f"\nAll medicines in inventory: {resp.total}")
    for item in resp.items:
        flag = " ⚠ EXPIRING" if item.expires_in_days <= 30 else ""
        flag += " 🔴 EXPIRED" if item.is_expired else ""
        flag += " ⬇ LOW"     if item.is_low_stock else ""
        print(f"  [{item.id}] {item.medicine_name:<35} qty:{item.quantity:<5} exp:{item.expiry_date}{flag}")

    # check_stock tests
    print("\n── check_stock() tests ────────────────────────────────")
    for name in ["Dolo 650", "Azithral 500", "Pan 40", "Nonexistent Drug XYZ"]:
        result = check_stock(name)
        status = f"✓ In stock ({result.quantity})" if result.found else "✗ Not in stock"
        if result.is_expired: status = "✗ EXPIRED"
        print(f"  '{name}' → {status}")

    # Expiry alerts
    print("\n── Expiry alerts (30 days) ────────────────────────────")
    alerts = get_expiry_alerts(30)
    print(f"  Total alerts : {alerts.total}")
    print(f"  Already expired : {alerts.already_expired}")
    print(f"  Expiring this month : {alerts.expiring_this_month}")
    for a in alerts.alerts:
        print(f"  {a.medicine_name:<35} expires in {a.expires_in_days} days")
