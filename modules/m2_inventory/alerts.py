"""
modules/m2_inventory/alerts.py
================================
Alert logic for the inventory module.

Two kinds of alerts:
  1. Expiry alerts   — medicines expiring within N days
  2. Low stock alerts — medicines with quantity <= threshold

These are called by:
  - M7 dashboard top bar (shows count of alerts)
  - M8 notifications (sends WhatsApp alert to retailer daily)
  - GET /api/inventory/alerts (API endpoint)

All actual DB queries are in crud.py.
This file formats the alert data into human-readable messages.
"""

from modules.m2_inventory.crud import get_expiry_alerts, get_all_medicines
from modules.m2_inventory.models import ExpiryAlertItem, InventoryItem


LOW_STOCK_THRESHOLD = 10   # medicines with qty <= this trigger low-stock alert


# ─────────────────────────────────────────────────────────────
# EXPIRY ALERTS
# ─────────────────────────────────────────────────────────────

def get_expiry_alert_summary(days: int = 30) -> dict:
    """
    Returns a summary dict of expiry alerts for the dashboard header.

    Called by:
      - M7 dashboard (top warning bar)
      - M8 notifications (daily check)

    Returns:
      {
        "total": 3,
        "already_expired": 1,
        "expiring_soon": 2,
        "items": [...ExpiryAlertItem],
        "message": "⚠ 1 medicine expired, 2 expiring within 30 days"
      }
    """
    alerts = get_expiry_alerts(days=days)

    if alerts.total == 0:
        message = "✓ All medicines within expiry date"
    else:
        parts = []
        if alerts.already_expired > 0:
            parts.append(f"{alerts.already_expired} already expired")
        if alerts.expiring_this_month > 0:
            parts.append(f"{alerts.expiring_this_month} expiring within {days} days")
        message = "⚠ " + ", ".join(parts)

    return {
        "total":           alerts.total,
        "already_expired": alerts.already_expired,
        "expiring_soon":   alerts.expiring_this_month,
        "items":           alerts.alerts,
        "message":         message,
    }


def format_expiry_whatsapp_message(days: int = 30) -> str:
    """
    Formats a WhatsApp-ready expiry alert message for the retailer.
    Called by M8 notifications module.

    Example output:
      ⚠ PharmAI Expiry Alert

      2 medicines need attention:

      🔴 Omez 20 Capsule — EXPIRED (40 units)
      🟡 Allegra 120 Tablet — expires in 12 days (25 units)

      Please remove expired stock and reorder if needed.
    """
    alerts = get_expiry_alerts(days=days)

    if alerts.total == 0:
        return "✓ PharmAI: All medicines are within expiry date. No action needed."

    lines = [f"⚠ PharmAI Expiry Alert\n\n{alerts.total} medicines need attention:\n"]

    for item in alerts.alerts:
        if item.expires_in_days < 0:
            lines.append(f"🔴 {item.medicine_name} — EXPIRED ({item.quantity} units)")
        elif item.expires_in_days <= 7:
            lines.append(f"🟠 {item.medicine_name} — expires in {item.expires_in_days} days ({item.quantity} units)")
        else:
            lines.append(f"🟡 {item.medicine_name} — expires in {item.expires_in_days} days ({item.quantity} units)")

    lines.append("\nPlease remove expired stock and reorder if needed.")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────
# LOW STOCK ALERTS
# ─────────────────────────────────────────────────────────────

def get_low_stock_items(threshold: int = LOW_STOCK_THRESHOLD) -> list[InventoryItem]:
    """
    Returns medicines with quantity at or below the threshold.

    Called by:
      - M7 dashboard
      - M8 notifications

    Args:
        threshold: quantity at or below which item is "low stock" (default 10)
    """
    all_resp = get_all_medicines()
    return [item for item in all_resp.items if item.quantity <= threshold and not item.is_expired]


def get_low_stock_summary(threshold: int = LOW_STOCK_THRESHOLD) -> dict:
    """
    Returns a summary dict of low stock medicines.

    Returns:
      {
        "total": 1,
        "items": [...InventoryItem],
        "message": "⚠ 1 medicine running low"
      }
    """
    items = get_low_stock_items(threshold)

    if not items:
        message = "✓ All medicines have sufficient stock"
    else:
        message = f"⚠ {len(items)} medicine{'s' if len(items) > 1 else ''} running low"

    return {
        "total":   len(items),
        "items":   items,
        "message": message,
    }


def format_low_stock_whatsapp_message(threshold: int = LOW_STOCK_THRESHOLD) -> str:
    """
    Formats a WhatsApp-ready low stock message for the retailer.
    Called by M8 notifications module.

    Example output:
      ⚠ PharmAI Low Stock Alert

      1 medicine is running low:

      🔸 Pan 40 Tablet — only 5 units left

      Consider ordering soon.
    """
    items = get_low_stock_items(threshold)

    if not items:
        return "✓ PharmAI: All medicines have sufficient stock."

    lines = [f"⚠ PharmAI Low Stock Alert\n\n{len(items)} medicine{'s' if len(items)>1 else ''} running low:\n"]
    for item in items:
        lines.append(f"🔸 {item.medicine_name} — only {item.quantity} unit{'s' if item.quantity != 1 else ''} left")

    lines.append("\nConsider ordering soon.")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────
# COMBINED SUMMARY — used by M7 dashboard header
# ─────────────────────────────────────────────────────────────

def get_all_alerts_summary() -> dict:
    """
    Combined summary of all alerts for the M7 dashboard top bar.

    Returns:
      {
        "expiry":    { total, already_expired, expiring_soon, message },
        "low_stock": { total, message },
        "has_alerts": True/False
      }
    """
    expiry    = get_expiry_alert_summary(days=30)
    low_stock = get_low_stock_summary()

    return {
        "expiry":     expiry,
        "low_stock":  low_stock,
        "has_alerts": expiry["total"] > 0 or low_stock["total"] > 0,
    }


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("── M2 Alerts test ─────────────────────────────────────")

    summary = get_all_alerts_summary()

    print("\nExpiry alerts:")
    print(" ", summary["expiry"]["message"])
    for item in summary["expiry"]["items"]:
        print(f"    {item.medicine_name} — {item.expires_in_days} days")

    print("\nLow stock alerts:")
    print(" ", summary["low_stock"]["message"])
    for item in summary["low_stock"]["items"]:
        print(f"    {item.medicine_name} — {item.quantity} units")

    print("\nWhatsApp message (expiry):")
    print(format_expiry_whatsapp_message())

    print("\nWhatsApp message (low stock):")
    print(format_low_stock_whatsapp_message())
