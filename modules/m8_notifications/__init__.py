# modules/m8_notifications/__init__.py
# Other modules import from M8 like this:
#
#   from modules.m8_notifications.whatsapp import notify_order_confirmed
#   from modules.m8_notifications.whatsapp import notify_wholesaler_replied
#   from modules.m8_notifications.alerts  import run_daily_alerts

__all__ = [
    "notify_retailer",
    "notify_wholesaler_replied",
    "notify_order_confirmed",
    "notify_expiry_alert",
    "notify_low_stock",
    "run_daily_alerts",
]
