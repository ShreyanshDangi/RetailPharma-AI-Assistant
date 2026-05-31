"""
modules/m8_notifications/whatsapp.py
=======================================
Sends WhatsApp notifications to the retailer (YOU).

Two modes controlled by USE_TWILIO in .env:

  USE_TWILIO=false (default — development mode)
    → Logs the message to notifications.log
    → Also saves to the notification_log DB table
    → No external service needed

  USE_TWILIO=true (when you're ready for real WhatsApp)
    → Sends actual WhatsApp message via Twilio sandbox
    → Requires Twilio free trial account
    → Free trial gives 100 messages

How to set up Twilio free WhatsApp (when ready):
  1. Sign up at https://twilio.com (free, no credit card for trial)
  2. Go to Messaging → Try it out → Send a WhatsApp message
  3. Follow the sandbox setup (send a join code from your WhatsApp)
  4. Copy your Account SID, Auth Token, and sandbox number
  5. Add them to .env and set USE_TWILIO=true

Public functions (called by M4 and M5):
  notify_wholesaler_replied(order_id, wholesaler_name, medicine_name)
  notify_order_confirmed(order_id, medicine_name, wholesaler_name, total)
  notify_expiry_alert(medicines_list)
  notify_low_stock(medicines_list)
  notify_retailer(message)   ← generic, used internally
"""

import os
import sqlite3
from datetime import datetime
from dotenv import load_dotenv
from modules.m8_notifications.models import NotifyResponse

load_dotenv()

# ── Config from .env ──────────────────────────────────────────
USE_TWILIO       = os.getenv("USE_TWILIO", "false").lower() == "true"
DB_PATH          = os.getenv("DATABASE_PATH", "database/inventory.db")
LOG_FILE         = "notifications.log"
RETAILER_WA      = os.getenv("RETAILER_WHATSAPP", "")
TWILIO_SID       = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_TOKEN     = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM      = os.getenv("TWILIO_FROM", "whatsapp:+14155238886")

# ── Twilio client (lazy load only if USE_TWILIO=true) ─────────
_twilio_client = None

def _get_twilio_client():
    """Lazy-load Twilio client only when needed."""
    global _twilio_client
    if _twilio_client is None:
        try:
            from twilio.rest import Client
            _twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)
        except ImportError:
            print("[M8] twilio package not installed. Run: pip install twilio")
        except Exception as e:
            print(f"[M8] Twilio client error: {e}")
    return _twilio_client


# ─────────────────────────────────────────────────────────────
# CORE SENDER
# ─────────────────────────────────────────────────────────────

def notify_retailer(message: str, notification_type: str = "general") -> NotifyResponse:
    """
    Send a WhatsApp notification to the retailer.

    In simulation mode (USE_TWILIO=false):
      - Writes to notifications.log with timestamp
      - Saves to notification_log DB table

    In Twilio mode (USE_TWILIO=true):
      - Sends real WhatsApp message to RETAILER_WHATSAPP
      - Also logs to file and DB

    Args:
        message:           The message to send
        notification_type: Type label for the DB log

    Returns:
        NotifyResponse with sent status and details

    Called by all other notify_* functions below.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ── Always log to file ────────────────────────────────────
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{now}] [{notification_type.upper()}]\n")
            f.write(message)
            f.write("\n" + "-" * 60 + "\n")
    except Exception as e:
        print(f"[M8] Log file write error: {e}")

    # ── Always save to DB ─────────────────────────────────────
    via    = "twilio" if USE_TWILIO else "log"
    status = "sent"

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            """
            INSERT INTO notification_log (type, message, sent_via, status, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (notification_type, message, via, "pending",
             datetime.now().isoformat(sep=" ", timespec="seconds")),
        )
        log_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[M8] DB log error: {e}")
        log_id = 0

    # ── Send via Twilio (if enabled) ──────────────────────────
    if USE_TWILIO:
        client = _get_twilio_client()

        if not client:
            status = "failed"
            detail = "Twilio client could not be initialized. Check credentials in .env"
            print(f"[M8] {detail}")

        elif not RETAILER_WA:
            status = "failed"
            detail = "RETAILER_WHATSAPP not set in .env"
            print(f"[M8] {detail}")

        else:
            try:
                msg = client.messages.create(
                    from_ = TWILIO_FROM,
                    to    = RETAILER_WA,
                    body  = message,
                )
                status = "sent"
                detail = f"Twilio SID: {msg.sid}"
                print(f"[M8] WhatsApp sent to {RETAILER_WA}: {msg.sid}")

            except Exception as e:
                status = "failed"
                detail = str(e)
                print(f"[M8] Twilio send failed: {e}")

        # Update DB status
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "UPDATE notification_log SET status=? WHERE rowid=?",
                (status, log_id)
            )
            conn.commit()
            conn.close()
        except Exception:
            pass

    else:
        # Simulation mode
        detail = f"Logged to {LOG_FILE} (USE_TWILIO=false)"
        print(f"[M8 Notification] {notification_type.upper()}")
        print(f"[M8] To     : {RETAILER_WA or 'retailer (set RETAILER_WHATSAPP in .env)'}")
        print(f"[M8] Message:\n{message}")
        print(f"[M8] Saved to: {LOG_FILE}")

        # Update DB status to sent
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "UPDATE notification_log SET status='sent' WHERE rowid=?",
                (log_id,)
            )
            conn.commit()
            conn.close()
        except Exception:
            pass

    return NotifyResponse(
        sent    = (status == "sent"),
        via     = via,
        message = message,
        detail  = detail if USE_TWILIO else f"Logged to {LOG_FILE}",
    )


# ─────────────────────────────────────────────────────────────
# SPECIFIC NOTIFICATION TRIGGERS
# These are called by M4 and M5 at the right moments
# ─────────────────────────────────────────────────────────────

def notify_wholesaler_replied(
    order_id:        int,
    wholesaler_name: str,
    medicine_name:   str,
) -> NotifyResponse:
    """
    Called by M4's flag_first_responder_node when a wholesaler replies.
    Tells the retailer that a reply arrived and order is ready to confirm.

    Called by:
        modules/m4_agent/nodes.py → flag_first_responder_node
    """
    message = (
        f"💊 PharmAI — Wholesaler Reply Received\n\n"
        f"Medicine  : {medicine_name}\n"
        f"Wholesaler: {wholesaler_name}\n"
        f"Status    : Reply received — order is ready\n\n"
        f"Order ID  : #{order_id}\n"
        f"Action    : Go to PharmAI dashboard → Order Medicine → Confirm Order\n\n"
        f"Or confirm via API:\n"
        f"POST /api/orders/confirm/{order_id}"
    )
    return notify_retailer(message, notification_type="wholesaler_replied")


def notify_order_confirmed(
    order_id:        int,
    medicine_name:   str,
    wholesaler_name: str,
    total_amount:    float = 0.0,
) -> NotifyResponse:
    """
    Called by M5's confirm_order() after an order is confirmed and PDF generated.
    Tells the retailer the order is placed and PDF is ready.

    Called by:
        modules/m5_order/order_placer.py → confirm_order()
    """
    message = (
        f"✅ PharmAI — Order Confirmed\n\n"
        f"Order ID  : #{order_id}\n"
        f"Medicine  : {medicine_name}\n"
        f"Supplier  : {wholesaler_name}\n"
        f"Total     : ₹{total_amount:.2f}\n\n"
        f"Purchase order PDF is ready.\n"
        f"Download: GET /api/orders/download-pdf/{order_id}\n\n"
        f"Mark as delivered when medicines arrive:\n"
        f"PUT /api/orders/{order_id}/status → delivered"
    )
    return notify_retailer(message, notification_type="order_confirmed")


def notify_expiry_alert(medicines_list: list[dict]) -> NotifyResponse:
    """
    Called daily by the expiry alert scheduler.
    Tells the retailer which medicines are expiring soon.

    medicines_list format:
        [{"medicine_name": "Omez 20", "expiry_date": "2025-08-31", "expires_in_days": -5, "quantity": 40}]

    Called by:
        Alert scheduler or manually via POST /api/notify/expiry-alert
        Also callable from M2 alerts
    """
    if not medicines_list:
        return notify_retailer(
            "✅ PharmAI: All medicines within expiry date. No action needed.",
            notification_type="expiry_alert"
        )

    lines = [f"⚠️ PharmAI — Expiry Alert\n\n{len(medicines_list)} medicine(s) need attention:\n"]

    for med in medicines_list:
        days = med.get("expires_in_days", 0)
        name = med.get("medicine_name", "Unknown")
        qty  = med.get("quantity", 0)

        if days < 0:
            lines.append(f"🔴 {name} — EXPIRED ({abs(days)} days ago) · {qty} units remaining")
        elif days <= 7:
            lines.append(f"🟠 {name} — expires in {days} day(s) · {qty} units")
        else:
            lines.append(f"🟡 {name} — expires in {days} days · {qty} units")

    lines.append("\nPlease remove expired stock and reorder if needed.")
    lines.append("Go to: PharmAI Dashboard → My Inventory")

    return notify_retailer("\n".join(lines), notification_type="expiry_alert")


def notify_low_stock(medicines_list: list[dict]) -> NotifyResponse:
    """
    Called when any medicine drops below the low stock threshold.
    Tells the retailer to reorder soon.

    Called by:
        Alert scheduler or manually via POST /api/notify/low-stock-alert
    """
    if not medicines_list:
        return notify_retailer(
            "✅ PharmAI: All medicines have sufficient stock.",
            notification_type="low_stock"
        )

    lines = [f"⬇️ PharmAI — Low Stock Alert\n\n{len(medicines_list)} medicine(s) running low:\n"]

    for med in medicines_list:
        name = med.get("medicine_name", "Unknown")
        qty  = med.get("quantity", 0)
        lines.append(f"🔸 {name} — only {qty} unit(s) left")

    lines.append("\nConsider reordering soon.")
    lines.append("Go to: PharmAI Dashboard → Order Medicine")

    return notify_retailer("\n".join(lines), notification_type="low_stock")


# ─────────────────────────────────────────────────────────────
# READ NOTIFICATION LOGS
# ─────────────────────────────────────────────────────────────

def get_notification_logs(limit: int = 50) -> list[dict]:
    """
    Return recent notification logs from the DB.
    Called by GET /api/notify/logs
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur  = conn.cursor()
        cur.execute(
            "SELECT * FROM notification_log ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
        rows = cur.fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"[M8] DB read error: {e}")
        return []


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")

    print("── M8 Notification Test ───────────────────────────────")
    print(f"Mode: {'Twilio WhatsApp' if USE_TWILIO else 'Simulation (log file)'}")
    print(f"Log : {LOG_FILE}")
    print()

    # Test 1: Generic
    r1 = notify_retailer("Test notification — PharmAI system is running.", "test")
    print(f"Result: sent={r1.sent} via={r1.via}")
    print()

    # Test 2: Wholesaler replied
    r2 = notify_wholesaler_replied(7, "Rajasthan Pharma Distributors", "Azithral 500 Tablet")
    print(f"Wholesaler reply notification: sent={r2.sent}")
    print()

    # Test 3: Order confirmed
    r3 = notify_order_confirmed(1, "Azithral 500 Tablet", "Rajasthan Pharma Distributors", 980.0)
    print(f"Order confirmed notification: sent={r3.sent}")
    print()

    # Test 4: Expiry alert
    test_meds = [
        {"medicine_name": "Omez 20 Capsule",   "expiry_date": "2025-08-31", "expires_in_days": -5,  "quantity": 40},
        {"medicine_name": "Allegra 120 Tablet", "expiry_date": "2025-07-31", "expires_in_days": 12, "quantity": 25},
    ]
    r4 = notify_expiry_alert(test_meds)
    print(f"Expiry alert notification: sent={r4.sent}")
    print()

    # Test 5: Low stock
    low_meds = [{"medicine_name": "Pan 40 Tablet", "quantity": 5}]
    r5 = notify_low_stock(low_meds)
    print(f"Low stock notification: sent={r5.sent}")
    print()

    print(f"All notifications written to: {LOG_FILE}")
    print("Check the file to see all messages.")
    print()

    # Print log file contents
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        print("── notifications.log contents ─────────────────────────")
        print(content[-2000:] if len(content) > 2000 else content)
    except FileNotFoundError:
        print(f"{LOG_FILE} not created yet")
