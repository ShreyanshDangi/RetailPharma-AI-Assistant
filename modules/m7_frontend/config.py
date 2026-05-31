"""
modules/m7_frontend/config.py
================================
Shared configuration and helper functions for the Streamlit dashboard.
Every page imports from here.
"""

import requests
import streamlit as st

# ── API base URL ──────────────────────────────────────────────
API = "http://localhost:8000"

# ── Schedule badge colours ────────────────────────────────────
SCHEDULE_COLOURS = {
    "OTC": "🟢",
    "H":   "🔵",
    "H1":  "🟠",
    "X":   "🔴",
}


# ─────────────────────────────────────────────────────────────
# SAFE API CALLER — shows a clean error instead of crashing
# ─────────────────────────────────────────────────────────────

def api_get(path: str, params: dict = None) -> dict | list | None:
    """
    GET request to the FastAPI backend.
    Returns parsed JSON or None on failure.
    """
    try:
        resp = requests.get(f"{API}{path}", params=params, timeout=10)
        if resp.status_code == 200:
            return resp.json()
        else:
            st.error(f"API error {resp.status_code}: {resp.text[:200]}")
            return None
    except requests.exceptions.ConnectionError:
        st.error(
            "❌ Cannot connect to the API server. "
            "Make sure it is running: `uvicorn api.main:app --reload --port 8000`"
        )
        return None
    except Exception as e:
        st.error(f"Request failed: {e}")
        return None


def api_post(path: str, json: dict = None, files=None, data=None) -> dict | None:
    """POST request to the FastAPI backend."""
    try:
        resp = requests.post(
            f"{API}{path}", json=json, files=files, data=data, timeout=30
        )
        if resp.status_code in (200, 201, 202):
            return resp.json()
        else:
            st.error(f"API error {resp.status_code}: {resp.text[:300]}")
            return None
    except requests.exceptions.ConnectionError:
        st.error(
            "❌ Cannot connect to the API server. "
            "Make sure it is running: `uvicorn api.main:app --reload --port 8000`"
        )
        return None
    except Exception as e:
        st.error(f"Request failed: {e}")
        return None


def api_put(path: str, json: dict = None) -> dict | None:
    """PUT request to the FastAPI backend."""
    try:
        resp = requests.put(f"{API}{path}", json=json, timeout=10)
        if resp.status_code == 200:
            return resp.json()
        else:
            st.error(f"API error {resp.status_code}: {resp.text[:200]}")
            return None
    except Exception as e:
        st.error(f"Request failed: {e}")
        return None


def api_delete(path: str) -> bool:
    """DELETE request. Returns True if successful."""
    try:
        resp = requests.delete(f"{API}{path}", timeout=10)
        return resp.status_code == 200
    except Exception as e:
        st.error(f"Delete failed: {e}")
        return False


# ─────────────────────────────────────────────────────────────
# UI HELPERS
# ─────────────────────────────────────────────────────────────

def schedule_badge(schedule: str) -> str:
    """Return an emoji badge for a schedule type."""
    return SCHEDULE_COLOURS.get(schedule.upper(), "⚪") + f" {schedule}"


def expiry_colour(expires_in_days: int) -> str:
    """Return a CSS colour string based on days until expiry."""
    if expires_in_days < 0:
        return "red"
    elif expires_in_days <= 30:
        return "orange"
    return "green"


def format_inr(amount: float) -> str:
    """Format a number as Indian Rupees."""
    return f"₹ {amount:,.2f}"


def status_badge(status: str) -> str:
    """Return an emoji for an order/agent status."""
    badges = {
        "pending":        "⏳ Pending",
        "in_stock":       "✅ In Stock",
        "no_wholesalers": "❌ No Wholesalers",
        "requests_sent":  "📤 Requests Sent",
        "reply_received": "📩 Reply Received",
        "order_ready":    "🎯 Order Ready",
        "timed_out":      "⏰ Timed Out",
        "confirmed":      "✅ Confirmed",
        "delivered":      "📦 Delivered",
        "cancelled":      "❌ Cancelled",
        "error":          "⚠️ Error",
    }
    return badges.get(status, f"• {status}")


def check_api_health() -> bool:
    """Check if the FastAPI server is running. Returns True if up."""
    try:
        resp = requests.get(f"{API}/health", timeout=3)
        return resp.status_code == 200
    except Exception:
        return False
