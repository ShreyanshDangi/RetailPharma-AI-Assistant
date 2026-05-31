"""
api/routers/notifications.py
==============================
FastAPI router for the Notifications module (M8).

Endpoints:
  POST /api/notify/test              → send a test WhatsApp to yourself
  POST /api/notify/run-daily-check   → manually trigger expiry + low stock alerts
  POST /api/notify/expiry-alert      → manually trigger expiry alert
  POST /api/notify/low-stock-alert   → manually trigger low stock alert
  GET  /api/notify/logs              → view all notification logs
  GET  /api/notify/status            → check if Twilio is configured

Mounted in api/main.py
"""

from fastapi import APIRouter, Query
from modules.m8_notifications.whatsapp import (
    notify_retailer,
    notify_expiry_alert,
    notify_low_stock,
    get_notification_logs,
)
from modules.m8_notifications.alerts import (
    run_daily_alerts,
    _get_expiring_medicines,
    _get_low_stock_medicines,
)
from modules.m8_notifications.models import (
    TestNotifyRequest,
    NotifyResponse,
    NotificationLogResponse,
    NotificationLog,
)
import os

router = APIRouter(prefix="/api/notify", tags=["Notifications"])


# ── STATUS ────────────────────────────────────────────────────

@router.get("/status")
def get_status():
    """
    Check the current notification configuration.
    Shows whether Twilio is enabled and what phone number is set.
    """
    use_twilio     = os.getenv("USE_TWILIO", "false").lower() == "true"
    retailer_wa    = os.getenv("RETAILER_WHATSAPP", "")
    twilio_sid     = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_token   = os.getenv("TWILIO_AUTH_TOKEN", "")

    return {
        "mode":                "twilio" if use_twilio else "simulation",
        "use_twilio":          use_twilio,
        "retailer_whatsapp":   retailer_wa if retailer_wa else "not set",
        "twilio_configured":   bool(twilio_sid and twilio_token),
        "log_file":            "notifications.log",
        "description": (
            "Twilio WhatsApp active — messages go to your phone"
            if use_twilio
            else "Simulation mode — messages saved to notifications.log"
        ),
    }


# ── TEST ──────────────────────────────────────────────────────

@router.post("/test", response_model=NotifyResponse)
def send_test(data: TestNotifyRequest):
    """
    Send a test notification to yourself.
    Use this to verify Twilio is set up correctly.

    In simulation mode: writes to notifications.log
    In Twilio mode: sends real WhatsApp to RETAILER_WHATSAPP

    Example:
      POST /api/notify/test
      {"message": "Hello from PharmAI!"}
    """
    return notify_retailer(data.message, notification_type="test")


# ── DAILY CHECK ───────────────────────────────────────────────

@router.post("/run-daily-check")
def run_daily():
    """
    Manually trigger the daily alert checks.
    Checks for expiring medicines and low stock, sends notifications.

    In real use you would schedule this to run once per day.
    For Windows: use Task Scheduler to call this endpoint daily.
    For Linux: use a cron job.

    Can also be called manually from the M7 dashboard settings.
    """
    return run_daily_alerts()


# ── EXPIRY ALERT ──────────────────────────────────────────────

@router.post("/expiry-alert", response_model=NotifyResponse)
def send_expiry_alert(
    days: int = Query(30, description="Alert for medicines expiring within this many days")
):
    """
    Manually trigger an expiry alert notification.
    Reads your inventory and sends alerts for medicines expiring soon.

    Example:
      POST /api/notify/expiry-alert?days=30
    """
    medicines = _get_expiring_medicines(days=days)
    return notify_expiry_alert(medicines)


# ── LOW STOCK ALERT ───────────────────────────────────────────

@router.post("/low-stock-alert", response_model=NotifyResponse)
def send_low_stock_alert(
    threshold: int = Query(10, description="Alert for medicines with qty at or below this")
):
    """
    Manually trigger a low stock alert notification.
    Reads your inventory and alerts for medicines running low.

    Example:
      POST /api/notify/low-stock-alert?threshold=10
    """
    medicines = _get_low_stock_medicines(threshold=threshold)
    return notify_low_stock(medicines)


# ── LOGS ──────────────────────────────────────────────────────

@router.get("/logs", response_model=NotificationLogResponse)
def get_logs(
    limit: int = Query(50, description="How many recent logs to return")
):
    """
    View recent notification logs from the DB.
    Shows all notifications sent (or simulated), newest first.
    """
    logs_raw = get_notification_logs(limit=limit)

    logs = []
    for r in logs_raw:
        logs.append(NotificationLog(
            id         = r.get("id", 0),
            type       = r.get("type", ""),
            message    = r.get("message", ""),
            sent_via   = r.get("sent_via", "log"),
            status     = r.get("status", "sent"),
            created_at = r.get("created_at", ""),
        ))

    return NotificationLogResponse(logs=logs, total=len(logs))
