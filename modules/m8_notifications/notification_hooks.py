"""
modules/m8_notifications/notification_hooks.py
================================================
Safe notification hooks that M4 and M5 call.

Designed to NEVER crash the calling module — all errors are caught silently.
If notifications fail (Twilio down, DB error), M4/M5 continue normally.

Usage in M4 nodes.py (flag_first_responder_node) — add at the end:
    from modules.m8_notifications.notification_hooks import fire_wholesaler_replied
    fire_wholesaler_replied(order_request_id, wholesaler_name, medicine_name)

Usage in M5 order_placer.py (confirm_order) — add after saving order:
    from modules.m8_notifications.notification_hooks import fire_order_confirmed
    fire_order_confirmed(order_id, medicine_name, wholesaler_name, total_amount)
"""

def fire_wholesaler_replied(
    order_request_id: int,
    wholesaler_name:  str,
    medicine_name:    str,
):
    """
    Safe hook — call this from M4's flag_first_responder_node.
    Silently ignores all errors so M4 is never interrupted.
    """
    try:
        from modules.m8_notifications.whatsapp import notify_wholesaler_replied
        notify_wholesaler_replied(order_request_id, wholesaler_name, medicine_name)
    except Exception as e:
        print(f"[M8 Hook] notify_wholesaler_replied skipped: {e}")


def fire_order_confirmed(
    order_id:        int,
    medicine_name:   str,
    wholesaler_name: str,
    total_amount:    float,
):
    """
    Safe hook — call this from M5's confirm_order().
    Silently ignores all errors so M5 is never interrupted.
    """
    try:
        from modules.m8_notifications.whatsapp import notify_order_confirmed
        notify_order_confirmed(order_id, medicine_name, wholesaler_name, total_amount)
    except Exception as e:
        print(f"[M8 Hook] notify_order_confirmed skipped: {e}")


def fire_daily_alerts():
    """
    Safe hook — call this from a scheduler or API endpoint.
    """
    try:
        from modules.m8_notifications.alerts import run_daily_alerts
        return run_daily_alerts()
    except Exception as e:
        print(f"[M8 Hook] run_daily_alerts skipped: {e}")
        return {}
