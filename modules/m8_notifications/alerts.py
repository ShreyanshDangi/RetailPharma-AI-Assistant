"""
modules/m8_notifications/alerts.py
=====================================
Alert trigger logic — decides WHEN to send notifications.

This module is called by:
  - M4 nodes.py → flag_first_responder_node (wholesaler replied)
  - M5 order_placer.py → confirm_order() (order confirmed)
  - POST /api/notify/run-daily-check (run manually or on a schedule)

The actual sending is done by whatsapp.py.
This file decides WHAT to check and WHEN to trigger.
"""

import os
import sqlite3
from dotenv import load_dotenv
from modules.m8_notifications.whatsapp import (
    notify_wholesaler_replied,
    notify_order_confirmed,
    notify_expiry_alert,
    notify_low_stock,
    notify_retailer,
)

load_dotenv()

DB_PATH             = os.getenv("DATABASE_PATH", "database/inventory.db")
LOW_STOCK_THRESHOLD = 10


# ─────────────────────────────────────────────────────────────
# TRIGGERED BY M4 — called after a wholesaler reply arrives
# ─────────────────────────────────────────────────────────────

def on_wholesaler_replied(order_request_id: int):
    """
    Triggered by M4's flag_first_responder_node.
    Reads the winner details from DB and sends notification.

    Called by:
        modules/m4_agent/nodes.py → flag_first_responder_node
        (add one line at the end of that function)
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur  = conn.cursor()

        cur.execute(
            """
            SELECT or2.medicine_name, or2.id,
                   w.name as wholesaler_name
            FROM order_requests or2
            JOIN wholesalers w ON or2.wholesaler_id = w.id
            WHERE or2.id = ?
            """,
            (order_request_id,)
        )
        row = cur.fetchone()
        conn.close()

        if row:
            notify_wholesaler_replied(
                order_id        = row["id"],
                wholesaler_name = row["wholesaler_name"],
                medicine_name   = row["medicine_name"],
            )
    except Exception as e:
        print(f"[M8 Alerts] on_wholesaler_replied error: {e}")


# ─────────────────────────────────────────────────────────────
# TRIGGERED BY M5 — called after an order is confirmed
# ─────────────────────────────────────────────────────────────

def on_order_confirmed(
    order_id:        int,
    medicine_name:   str,
    wholesaler_name: str,
    total_amount:    float,
):
    """
    Triggered by M5's confirm_order() after PDF is generated.
    Sends order confirmation notification to retailer.

    Called by:
        modules/m5_order/order_placer.py → confirm_order()
        (add one line after saving the order to DB)
    """
    notify_order_confirmed(
        order_id        = order_id,
        medicine_name   = medicine_name,
        wholesaler_name = wholesaler_name,
        total_amount    = total_amount,
    )


# ─────────────────────────────────────────────────────────────
# DAILY CHECK — run once a day or manually via API
# ─────────────────────────────────────────────────────────────

def run_daily_alerts() -> dict:
    """
    Run all daily alert checks:
      1. Check for expiring/expired medicines (M2 inventory)
      2. Check for low stock medicines (M2 inventory)

    Can be triggered by:
      - POST /api/notify/run-daily-check
      - A scheduled task (Windows Task Scheduler or cron)
      - Manually from terminal: python -m modules.m8_notifications.alerts

    Returns a summary of what was checked and sent.
    """
    summary = {
        "expiry_alerts_sent": False,
        "low_stock_alerts_sent": False,
        "expiry_count": 0,
        "low_stock_count": 0,
        "messages": [],
    }

    print("[M8 Daily] Running daily alert checks...")

    # ── Check expiry ──────────────────────────────────────────
    expiring = _get_expiring_medicines(days=30)
    if expiring:
        result = notify_expiry_alert(expiring)
        summary["expiry_alerts_sent"] = result.sent
        summary["expiry_count"]       = len(expiring)
        summary["messages"].append(
            f"Expiry alert sent for {len(expiring)} medicine(s)"
        )
        print(f"[M8 Daily] Expiry alert: {len(expiring)} medicines → sent={result.sent}")
    else:
        summary["messages"].append("No expiry alerts needed")
        print("[M8 Daily] No expiry alerts needed")

    # ── Check low stock ───────────────────────────────────────
    low_stock = _get_low_stock_medicines()
    if low_stock:
        result = notify_low_stock(low_stock)
        summary["low_stock_alerts_sent"] = result.sent
        summary["low_stock_count"]       = len(low_stock)
        summary["messages"].append(
            f"Low stock alert sent for {len(low_stock)} medicine(s)"
        )
        print(f"[M8 Daily] Low stock alert: {len(low_stock)} medicines → sent={result.sent}")
    else:
        summary["messages"].append("No low stock alerts needed")
        print("[M8 Daily] No low stock alerts needed")

    return summary


# ─────────────────────────────────────────────────────────────
# DB HELPERS — read data for alert checks
# ─────────────────────────────────────────────────────────────

def _get_expiring_medicines(days: int = 30) -> list[dict]:
    """Get medicines expiring within `days` days (including already expired)."""
    from datetime import date, timedelta
    cutoff = (date.today() + timedelta(days=days)).isoformat()
    today  = date.today().isoformat()

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur  = conn.cursor()
        cur.execute(
            "SELECT * FROM inventory WHERE expiry_date <= ? ORDER BY expiry_date ASC",
            (cutoff,)
        )
        rows = cur.fetchall()
        conn.close()

        result = []
        for r in rows:
            try:
                from datetime import date as dobj
                exp_date        = dobj.fromisoformat(r["expiry_date"])
                expires_in_days = (exp_date - dobj.today()).days
            except Exception:
                expires_in_days = 0

            result.append({
                "medicine_name":   r["medicine_name"],
                "expiry_date":     r["expiry_date"],
                "expires_in_days": expires_in_days,
                "quantity":        r["quantity"],
            })
        return result

    except Exception as e:
        print(f"[M8 Alerts] DB error reading expiry: {e}")
        return []


def _get_low_stock_medicines(threshold: int = LOW_STOCK_THRESHOLD) -> list[dict]:
    """Get medicines with quantity at or below threshold."""
    from datetime import date
    today = date.today().isoformat()

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur  = conn.cursor()
        cur.execute(
            """
            SELECT medicine_name, quantity, expiry_date
            FROM inventory
            WHERE quantity <= ?
              AND expiry_date >= ?
            ORDER BY quantity ASC
            """,
            (threshold, today),
        )
        rows = cur.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    except Exception as e:
        print(f"[M8 Alerts] DB error reading low stock: {e}")
        return []


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")

    print("── M8 Daily Alerts Test ───────────────────────────────")
    summary = run_daily_alerts()
    print()
    print("── Summary ────────────────────────────────────────────")
    for msg in summary["messages"]:
        print(f"  • {msg}")
    print(f"  Expiry count   : {summary['expiry_count']}")
    print(f"  Low stock count: {summary['low_stock_count']}")
