"""
modules/m4_agent/nodes.py
===========================
All 6 node functions. Each node updates _sessions directly
so Streamlit can read live progress.
"""

import sqlite3
import os
import time
from datetime import datetime
from dotenv import load_dotenv

from modules.m2_inventory.crud import check_stock
from modules.m3_wholesaler.mapper import get_wholesalers_for_medicine
from modules.m3_wholesaler.crud import get_replies_for_order
from modules.m4_agent.reply_parser import parse_wholesaler_reply
from modules.m8_notifications.notification_hooks import fire_wholesaler_replied

load_dotenv()

DB_PATH            = os.getenv("DATABASE_PATH", "database/inventory.db")
POLL_INTERVAL_SECS = 10
MAX_WAIT_SECS      = 600


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _log(session_id: str, message: str):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[M4 Agent | {session_id[:8]} | {ts}] {message}")


def _update_session(session_id: str, updates: dict):
    """Update the in-memory session so Streamlit sees live progress."""
    try:
        from modules.m4_agent.graph import _sessions
        if session_id in _sessions:
            _sessions[session_id].update(updates)
    except Exception:
        pass


# ── NODE 1 ────────────────────────────────────────────────────

def check_stock_node(state: dict) -> dict:
    medicine_name    = state["medicine_name"]
    quantity_needed  = state.get("quantity", 1)   # ← use requested quantity
    session_id       = state["session_id"]

    _log(session_id, f"Node 1: Checking stock for '{medicine_name}' (need {quantity_needed} units)")

    result = check_stock(medicine_name)

    if result.found and not result.is_expired and result.quantity >= quantity_needed:
        # Enough stock — no need to order
        _log(session_id, f"  ✓ Sufficient stock — {result.quantity} units available (need {quantity_needed}). No order needed.")
        updates = {
            "stock_found":    True,
            "stock_quantity": result.quantity,
            "status":         "in_stock",
        }
        _update_session(session_id, updates)
        return updates

    elif result.found and not result.is_expired and result.quantity < quantity_needed:
        # Some stock but not enough
        _log(session_id, f"  ✗ Insufficient stock — only {result.quantity} units (need {quantity_needed}). Ordering...")
        updates = {
            "stock_found":    False,
            "stock_quantity": result.quantity,
            "status":         "pending",
        }
        _update_session(session_id, updates)
        return updates

    elif result.is_expired:
        _log(session_id, f"  ✗ Stock is expired. Ordering fresh stock...")
        updates = {
            "stock_found":    False,
            "stock_quantity": 0,
            "status":         "pending",
        }
        _update_session(session_id, updates)
        return updates

    else:
        # Not in stock at all
        _log(session_id, f"  ✗ Not in inventory. Proceeding to find wholesalers.")
        updates = {
            "stock_found":    False,
            "stock_quantity": 0,
            "status":         "pending",
        }
        _update_session(session_id, updates)
        return updates


# ── NODE 2 ────────────────────────────────────────────────────

def find_wholesalers_node(state: dict) -> dict:
    medicine_name = state["medicine_name"]
    session_id    = state["session_id"]

    _log(session_id, f"Node 2: Finding wholesalers for '{medicine_name}'")

    result = get_wholesalers_for_medicine(medicine_name)

    _log(session_id, f"  Manufacturer : {result.manufacturer}")
    _log(session_id, f"  Wholesalers  : {result.total_wholesalers} found")

    if result.total_wholesalers == 0:
        _log(session_id, f"  No wholesalers found.")
        updates = {
            "manufacturer":     result.manufacturer,
            "wholesalers":      [],
            "wholesaler_count": 0,
            "status":           "no_wholesalers",
            "error_message":    f"No wholesalers found for {result.manufacturer}",
        }
        _update_session(session_id, updates)
        return updates

    wholesaler_dicts = [w.model_dump() for w in result.wholesalers]
    for w in result.wholesalers:
        _log(session_id, f"  -> {w.name} | {w.whatsapp_number}")

    updates = {
        "manufacturer":     result.manufacturer,
        "wholesalers":      wholesaler_dicts,
        "wholesaler_count": result.total_wholesalers,
        "status":           "pending",
    }
    _update_session(session_id, updates)
    return updates


# ── NODE 3 ────────────────────────────────────────────────────

def send_requests_node(state: dict) -> dict:
    wholesalers   = state["wholesalers"]
    medicine_name = state["medicine_name"]
    quantity      = state["quantity"]
    session_id    = state["session_id"]

    _log(session_id, f"Node 3: Sending requests to {len(wholesalers)} wholesalers")

    conn    = _get_conn()
    cur     = conn.cursor()
    req_ids = []
    sent    = 0
    now     = datetime.now().isoformat(sep=" ", timespec="seconds")

    for w in wholesalers:
        cur.execute(
            """
            INSERT INTO order_requests
                (medicine_name, quantity, wholesaler_id, status, session_id, sent_at)
            VALUES (?, ?, ?, 'pending', ?, ?)
            """,
            (medicine_name, quantity, w["id"], session_id, now),
        )
        req_id = cur.lastrowid
        req_ids.append(req_id)
        sent += 1

        wa_message = (
            f"Namaskar {w['name']},\n"
            f"Kya aapke paas {medicine_name} available hai?\n"
            f"Quantity chahiye: {quantity} units.\n"
            f"Kripya reply karein — PharmAI System"
        )
        _log(session_id, f"  [WA-> {w['name']}] {wa_message[:80]}...")

    conn.commit()
    conn.close()

    _log(session_id, f"  {sent} requests created. Waiting for replies...")

    # ── CRITICAL: update session immediately so Streamlit shows simulator ──
    updates = {
        "order_request_ids": req_ids,
        "requests_sent":     sent,
        "status":            "requests_sent",
    }
    _update_session(session_id, updates)
    return updates


# ── NODE 4 ────────────────────────────────────────────────────

def wait_for_reply_node(state: dict) -> dict:
    order_request_ids = state["order_request_ids"]
    session_id        = state["session_id"]

    _log(session_id, f"Node 4: Waiting for replies")
    _log(session_id, f"  Order request IDs: {order_request_ids}")
    _log(session_id, f"  POST to /api/simulator/wholesaler-reply to reply now.")

    attempts   = 0
    start_time = time.time()

    while True:
        attempts += 1
        elapsed  = time.time() - start_time

        # Update poll count so dashboard shows activity
        _update_session(session_id, {"poll_attempts": attempts})

        for req_id in order_request_ids:
            replies = get_replies_for_order(req_id)
            if replies:
                first = replies[0]
                _log(session_id, f"  Reply received from {first.wholesaler_name}")

                conn = _get_conn()
                conn.execute(
                    "UPDATE order_requests SET status='replied', replied_at=? WHERE id=?",
                    (datetime.now().isoformat(sep=" ", timespec="seconds"), req_id),
                )
                conn.commit()
                conn.close()

                updates = {
                    "first_reply":   first.model_dump(),
                    "poll_attempts": attempts,
                    "timed_out":     False,
                    "status":        "reply_received",
                }
                _update_session(session_id, updates)
                return updates

        if elapsed >= MAX_WAIT_SECS:
            _log(session_id, "  Timeout reached.")
            updates = {
                "first_reply":   None,
                "poll_attempts": attempts,
                "timed_out":     True,
                "status":        "timed_out",
            }
            _update_session(session_id, updates)
            return updates

        _log(session_id, f"  Poll #{attempts} — waiting {POLL_INTERVAL_SECS}s...")
        time.sleep(POLL_INTERVAL_SECS)


# ── NODE 5 ────────────────────────────────────────────────────

def parse_reply_node(state: dict) -> dict:
    first_reply   = state.get("first_reply") or {}
    medicine_name = state["medicine_name"]
    session_id    = state["session_id"]
    raw_message   = first_reply.get("raw_message", "")

    _log(session_id, "Node 5: Parsing reply with Gemini")

    parsed = parse_wholesaler_reply(raw_message, medicine_name)

    _log(session_id, f"  Available  : {parsed.available}")
    _log(session_id, f"  Price/unit : Rs{parsed.price_per_unit}")

    updates = {
        "parsed_available": parsed.available,
        "parsed_quantity":  parsed.quantity,
        "parsed_price":     parsed.price_per_unit,
        "parsed_date":      parsed.expected_date,
        "status":           "reply_received",
    }
    _update_session(session_id, updates)
    return updates


# ── NODE 6 ────────────────────────────────────────────────────

def flag_first_responder_node(state: dict) -> dict:
    first_reply   = state.get("first_reply") or {}
    parsed_price  = state.get("parsed_price", 0.0)
    session_id    = state["session_id"]
    medicine_name = state["medicine_name"]

    wholesaler_id   = first_reply.get("wholesaler_id", 0)
    wholesaler_name = first_reply.get("wholesaler_name", "Unknown")
    order_req_id    = first_reply.get("order_request_id", 0)
    final_price     = parsed_price if parsed_price > 0 else first_reply.get("price", 0.0)

    _log(session_id, "Node 6: Flagging first responder")
    _log(session_id, f"  Winner : {wholesaler_name} at Rs{final_price}/unit")

    conn = _get_conn()
    conn.execute(
        "UPDATE order_requests SET status='confirmed', confirmed_at=? WHERE id=?",
        (datetime.now().isoformat(sep=" ", timespec="seconds"), order_req_id),
    )
    conn.execute(
        "UPDATE order_requests SET status='cancelled' WHERE session_id=? AND id != ? AND status='pending'",
        (session_id, order_req_id),
    )
    conn.commit()
    conn.close()

    fire_wholesaler_replied(order_req_id, wholesaler_name, medicine_name)

    _log(session_id, f"  Order ready. Confirm via POST /api/orders/confirm/{order_req_id}")

    updates = {
        "winner_wholesaler_id":    wholesaler_id,
        "winner_wholesaler_name":  wholesaler_name,
        "winner_price":            final_price,
        "winner_order_request_id": order_req_id,
        "status":                  "order_ready",
    }
    _update_session(session_id, updates)
    return updates
