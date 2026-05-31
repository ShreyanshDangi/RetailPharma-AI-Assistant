"""
modules/m3_wholesaler/crud.py
================================
Database operations for the wholesaler mapping system.

Tables used (defined in database/schema.sql):
  - wholesalers
  - wholesaler_companies
  - wholesaler_replies     (written by simulator, read by M4)

Public functions:
  add_wholesaler(data)                    → WholesalerResult
  get_all_wholesalers()                   → WholesalerListResponse
  get_wholesaler_by_id(id)               → WholesalerResult | None
  get_wholesalers_by_company(company)    → list[WholesalerResult]
  delete_wholesaler(id)                  → bool
  save_reply(data)                       → WholesalerReply      ← called by simulator
  get_replies_for_order(order_req_id)    → list[WholesalerReply] ← called by M4
  get_all_replies()                      → WholesalerReplyListResponse
"""

import sqlite3
import os
from datetime import datetime
from dotenv import load_dotenv
from modules.m3_wholesaler.models import (
    WholesalerAddRequest,
    WholesalerResult,
    WholesalerListResponse,
    SimulatorReplyRequest,
    WholesalerReply,
    WholesalerReplyListResponse,
)

load_dotenv()

DB_PATH = os.getenv("DATABASE_PATH", "database/inventory.db")


# ─────────────────────────────────────────────────────────────
# DB HELPERS
# ─────────────────────────────────────────────────────────────

def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _build_wholesaler(row: sqlite3.Row, companies: list[str]) -> WholesalerResult:
    return WholesalerResult(
        id              = row["id"],
        name            = row["name"],
        address         = row["address"] or "",
        whatsapp_number = row["whatsapp_number"],
        email           = row["email"] or "",
        is_active       = bool(row["is_active"]),
        companies       = companies,
    )


def _get_companies_for_wholesaler(cur: sqlite3.Cursor, wholesaler_id: int) -> list[str]:
    cur.execute(
        "SELECT company_name FROM wholesaler_companies WHERE wholesaler_id = ? ORDER BY company_name",
        (wholesaler_id,),
    )
    return [r["company_name"] for r in cur.fetchall()]


# ─────────────────────────────────────────────────────────────
# CREATE WHOLESALER
# ─────────────────────────────────────────────────────────────

def add_wholesaler(data: WholesalerAddRequest) -> WholesalerResult:
    """
    Add a new wholesaler and their company list to the DB.
    Called by POST /api/wholesalers/add
    """
    conn = _get_conn()
    cur  = conn.cursor()

    cur.execute(
        """
        INSERT INTO wholesalers (name, address, whatsapp_number, email, is_active)
        VALUES (?, ?, ?, ?, 1)
        """,
        (data.name, data.address, data.whatsapp_number, data.email),
    )
    wholesaler_id = cur.lastrowid

    for company in data.companies:
        company = company.strip()
        if company:
            cur.execute(
                "INSERT INTO wholesaler_companies (wholesaler_id, company_name) VALUES (?, ?)",
                (wholesaler_id, company),
            )

    conn.commit()
    cur.execute("SELECT * FROM wholesalers WHERE id = ?", (wholesaler_id,))
    row = cur.fetchone()
    companies = _get_companies_for_wholesaler(cur, wholesaler_id)
    conn.close()
    return _build_wholesaler(row, companies)


# ─────────────────────────────────────────────────────────────
# READ ALL WHOLESALERS
# ─────────────────────────────────────────────────────────────

def get_all_wholesalers() -> WholesalerListResponse:
    """
    Return all wholesalers with their company lists.
    Called by GET /api/wholesalers/all and M7 dashboard.
    """
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute("SELECT * FROM wholesalers ORDER BY name")
    rows = cur.fetchall()

    results = []
    for row in rows:
        companies = _get_companies_for_wholesaler(cur, row["id"])
        results.append(_build_wholesaler(row, companies))

    conn.close()
    return WholesalerListResponse(wholesalers=results, total=len(results))


# ─────────────────────────────────────────────────────────────
# READ ONE WHOLESALER
# ─────────────────────────────────────────────────────────────

def get_wholesaler_by_id(wholesaler_id: int) -> WholesalerResult | None:
    """Get a single wholesaler by ID. Used by simulator and M4."""
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute("SELECT * FROM wholesalers WHERE id = ?", (wholesaler_id,))
    row  = cur.fetchone()
    if not row:
        conn.close()
        return None
    companies = _get_companies_for_wholesaler(cur, wholesaler_id)
    conn.close()
    return _build_wholesaler(row, companies)


# ─────────────────────────────────────────────────────────────
# SEARCH BY COMPANY — core mapping function used by mapper.py
# ─────────────────────────────────────────────────────────────

def get_wholesalers_by_company(company_name: str) -> list[WholesalerResult]:
    """
    Return all active wholesalers who stock a given manufacturer.
    Uses partial, case-insensitive matching so:
      "Micro Labs" matches "Micro Labs Ltd"
      "cipla" matches "Cipla Ltd"

    Called by:
      - mapper.get_wholesalers_for_medicine() → which calls this after M1 lookup
      - GET /api/wholesalers/by-company?company=Micro+Labs
    """
    conn = _get_conn()
    cur  = conn.cursor()

    cur.execute(
        """
        SELECT DISTINCT w.*
        FROM wholesalers w
        JOIN wholesaler_companies wc ON w.id = wc.wholesaler_id
        WHERE LOWER(wc.company_name) LIKE LOWER(?)
          AND w.is_active = 1
        ORDER BY w.name
        """,
        (f"%{company_name}%",),
    )
    rows = cur.fetchall()

    results = []
    for row in rows:
        companies = _get_companies_for_wholesaler(cur, row["id"])
        results.append(_build_wholesaler(row, companies))

    conn.close()
    return results


# ─────────────────────────────────────────────────────────────
# DELETE WHOLESALER
# ─────────────────────────────────────────────────────────────

def delete_wholesaler(wholesaler_id: int) -> bool:
    """Remove a wholesaler (cascade deletes their company entries too)."""
    conn = _get_conn()
    cur  = conn.cursor()
    cur.execute("DELETE FROM wholesalers WHERE id = ?", (wholesaler_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

"""
Paste this function into modules/m3_wholesaler/crud.py
at the bottom of the file, after delete_wholesaler.
"""

def update_wholesaler(wholesaler_id: int, data: dict) -> bool:
    """
    Update wholesaler details in place.
    Updates name, address, whatsapp, email and company list.
    Does NOT delete the wholesaler — just updates existing records.
    Only the company list is re-inserted (safe — no FK constraints on it).
    """
    conn = _get_conn()
    cur  = conn.cursor()

    # Update main wholesaler row
    cur.execute(
        """
        UPDATE wholesalers
        SET name=?, address=?, whatsapp_number=?, email=?
        WHERE id=?
        """,
        (
            data.get("name"),
            data.get("address", ""),
            data.get("whatsapp_number"),
            data.get("email", ""),
            wholesaler_id,
        )
    )

    # Replace company list only (no FK constraints here so safe to delete+insert)
    cur.execute(
        "DELETE FROM wholesaler_companies WHERE wholesaler_id=?",
        (wholesaler_id,)
    )
    for company in data.get("companies", []):
        company = company.strip()
        if company:
            cur.execute(
                "INSERT INTO wholesaler_companies (wholesaler_id, company_name) VALUES (?,?)",
                (wholesaler_id, company)
            )

    conn.commit()
    conn.close()
    return True


# ─────────────────────────────────────────────────────────────
# SIMULATOR — save a reply (YOU call this via the API)
# ─────────────────────────────────────────────────────────────

def save_reply(data: SimulatorReplyRequest) -> WholesalerReply:
    """
    Save a simulated wholesaler reply to the DB.
    Called by POST /api/simulator/wholesaler-reply when YOU post a reply.
    M4's wait_for_reply_node polls this table every 10 seconds.
    """
    now  = datetime.now().isoformat(sep=" ", timespec="seconds")
    conn = _get_conn()
    cur  = conn.cursor()

    cur.execute(
        """
        INSERT INTO wholesaler_replies
            (wholesaler_id, order_request_id, medicine_name,
             available, quantity, price, raw_message, replied_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data.wholesaler_id,
            data.order_request_id,
            data.medicine_name,
            1 if data.available else 0,
            data.quantity,
            data.price,
            data.message,
            now,
        ),
    )
    reply_id = cur.lastrowid
    conn.commit()

    # Fetch wholesaler name for the response
    cur.execute("SELECT name FROM wholesalers WHERE id = ?", (data.wholesaler_id,))
    w_row = cur.fetchone()
    wholesaler_name = w_row["name"] if w_row else "Unknown"
    conn.close()

    return WholesalerReply(
        id               = reply_id,
        wholesaler_id    = data.wholesaler_id,
        wholesaler_name  = wholesaler_name,
        order_request_id = data.order_request_id,
        medicine_name    = data.medicine_name,
        available        = data.available,
        quantity         = data.quantity,
        price            = data.price,
        raw_message      = data.message,
        replied_at       = now,
    )


# ─────────────────────────────────────────────────────────────
# READ REPLIES — called by M4 agent (polling loop)
# ─────────────────────────────────────────────────────────────

def get_replies_for_order(order_request_id: int) -> list[WholesalerReply]:
    """
    Get all replies for a specific order request session.
    Called by M4's wait_for_reply_node every 10 seconds.

    Returns only available=True replies so M4 can pick the first valid one.
    """
    conn = _get_conn()
    cur  = conn.cursor()

    cur.execute(
        """
        SELECT wr.*, w.name as wholesaler_name
        FROM wholesaler_replies wr
        JOIN wholesalers w ON wr.wholesaler_id = w.id
        WHERE wr.order_request_id = ?
          AND wr.available = 1
        ORDER BY wr.replied_at ASC
        """,
        (order_request_id,),
    )
    rows = cur.fetchall()
    conn.close()

    return [
        WholesalerReply(
            id               = r["id"],
            wholesaler_id    = r["wholesaler_id"],
            wholesaler_name  = r["wholesaler_name"],
            order_request_id = r["order_request_id"],
            medicine_name    = r["medicine_name"],
            available        = bool(r["available"]),
            quantity         = r["quantity"],
            price            = r["price"],
            raw_message      = r["raw_message"] or "",
            replied_at       = r["replied_at"],
        )
        for r in rows
    ]


def get_all_replies() -> WholesalerReplyListResponse:
    """
    Get all replies ever saved. Used by GET /api/simulator/replies.
    Useful for debugging during development.
    """
    conn = _get_conn()
    cur  = conn.cursor()

    cur.execute(
        """
        SELECT wr.*, w.name as wholesaler_name
        FROM wholesaler_replies wr
        JOIN wholesalers w ON wr.wholesaler_id = w.id
        ORDER BY wr.replied_at DESC
        """
    )
    rows = cur.fetchall()
    conn.close()

    replies = [
        WholesalerReply(
            id               = r["id"],
            wholesaler_id    = r["wholesaler_id"],
            wholesaler_name  = r["wholesaler_name"],
            order_request_id = r["order_request_id"] or 0,
            medicine_name    = r["medicine_name"],
            available        = bool(r["available"]),
            quantity         = r["quantity"],
            price            = r["price"],
            raw_message      = r["raw_message"] or "",
            replied_at       = r["replied_at"],
        )
        for r in rows
    ]
    return WholesalerReplyListResponse(replies=replies, total=len(replies))


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("── M3 Wholesaler CRUD test ────────────────────────────")

    all_w = get_all_wholesalers()
    print(f"\nTotal wholesalers in DB: {all_w.total}")
    for w in all_w.wholesalers:
        print(f"  [{w.id}] {w.name}")
        print(f"        WhatsApp : {w.whatsapp_number}")
        print(f"        Companies: {', '.join(w.companies[:3])}{'...' if len(w.companies)>3 else ''}")

    print("\n── get_wholesalers_by_company() ───────────────────────")
    for company in ["Micro Labs", "Cipla", "Sun Pharma", "Abbott"]:
        results = get_wholesalers_by_company(company)
        names   = [w.name for w in results]
        print(f"  '{company}' → {names if names else 'No wholesalers found'}")

    print("\n── get_all_replies() ──────────────────────────────────")
    replies = get_all_replies()
    if replies.total == 0:
        print("  No replies yet. Post to /api/simulator/wholesaler-reply to add some.")
    else:
        for r in replies.replies:
            print(f"  [{r.id}] {r.wholesaler_name} → {r.medicine_name} | available:{r.available} | ₹{r.price}")
