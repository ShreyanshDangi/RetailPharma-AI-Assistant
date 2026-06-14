# modules/m7_frontend/__init__.py
# Page modules — imported by streamlit_app.py

from modules.m7_frontend import (
    page_search,
    page_inventory,
    page_order,
    page_prescription,
    page_history,
)

__all__ = [
    "page_search",
    "page_inventory",
    "page_order",
    "page_prescription",
    "page_history",
]
