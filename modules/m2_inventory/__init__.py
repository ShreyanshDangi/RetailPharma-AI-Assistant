# modules/m2_inventory/__init__.py
# Import only the functions other modules actually need.
# crud.py and alerts.py load DB — import explicitly where used.
#
# Other modules use M2 like this:
#   from modules.m2_inventory.crud import check_stock
#   from modules.m2_inventory.alerts import get_all_alerts_summary

__all__ = ["check_stock", "get_expiry_alerts", "get_all_alerts_summary"]
