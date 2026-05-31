"""
api/routers/agent.py
======================
FastAPI router for the Agentic AI Ordering System (M4).
Fixed version — properly returns session_id immediately.
"""

import threading
from fastapi import APIRouter, HTTPException

from modules.m4_agent.graph import run_agent, get_session_status, get_all_sessions, _sessions
from modules.m4_agent.models import OrderRequest, OrderStartResponse, OrderSessionStatus

router = APIRouter(prefix="/api/agent", tags=["AI Ordering Agent"])


def _run_in_thread(medicine_name: str, quantity: int, session_id: str):
    """Run agent in a background thread."""
    try:
        run_agent(medicine_name, quantity, session_id=session_id)
    except Exception as e:
        print(f"[M4 Agent] Background thread error: {e}")


@router.post("/order", response_model=OrderStartResponse, status_code=202)
def start_order(data: OrderRequest):
    """
    Start the AI ordering agent for a medicine.
    Returns session_id immediately. Agent runs in background thread.
    """
    import uuid

    # Generate session_id HERE before starting the thread
    session_id = str(uuid.uuid4())[:12]

    # Pre-register the session so status polling works immediately
    _sessions[session_id] = {
        "medicine_name":           data.medicine_name,
        "quantity":                data.quantity,
        "session_id":              session_id,
        "status":                  "pending",
        "manufacturer":            "",
        "wholesalers":             [],
        "wholesaler_count":        0,
        "order_request_ids":       [],
        "requests_sent":           0,
        "first_reply":             None,
        "poll_attempts":           0,
        "timed_out":               False,
        "parsed_available":        False,
        "parsed_quantity":         0,
        "parsed_price":            0.0,
        "parsed_date":             "",
        "winner_wholesaler_id":    0,
        "winner_wholesaler_name":  "",
        "winner_price":            0.0,
        "winner_order_request_id": 0,
        "stock_found":             False,
        "stock_quantity":          0,
        "error_message":           "",
    }

    # Start agent in background thread
    t = threading.Thread(
        target=_run_in_thread,
        args=(data.medicine_name, data.quantity, session_id),
        daemon=True,
    )
    t.start()

    return OrderStartResponse(
        session_id    = session_id,
        medicine_name = data.medicine_name,
        quantity      = data.quantity,
        message       = (
            f"Agent started for '{data.medicine_name}'. "
            f"When status=requests_sent, use the simulator panel to post a reply."
        ),
        status_url = f"/api/agent/status/{session_id}",
    )


@router.get("/status/{session_id}", response_model=OrderSessionStatus)
def get_status(session_id: str):
    """Get the current status of an ordering session."""
    status = get_session_status(session_id)
    if not status:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found."
        )
    return status


@router.get("/sessions")
def list_sessions():
    """List all agent sessions (for debugging)."""
    sessions = get_all_sessions()
    return {"total": len(sessions), "sessions": sessions}
