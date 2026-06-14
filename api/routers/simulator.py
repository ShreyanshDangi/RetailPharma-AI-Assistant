"""
api/routers/simulator.py - UPDATED VERSION
Add GET /api/simulator/order-request-id endpoint.
Replace your existing api/routers/simulator.py with this file.
"""

from fastapi import APIRouter, HTTPException, Query
from modules.m3_wholesaler.crud import (
    save_reply, get_replies_for_order, get_all_replies
)
from modules.m3_wholesaler.models import SimulatorReplyRequest, WholesalerReply
import sqlite3, os

router = APIRouter(prefix="/api/simulator", tags=["Wholesaler Simulator"])


@router.post("/wholesaler-reply", response_model=WholesalerReply, status_code=201)
def post_reply(data: SimulatorReplyRequest):
    """
    Simulate a wholesaler reply.
    Called by both Streamlit and React frontend simulator panels.
    """
    return save_reply(data)


@router.get("/replies")
def get_replies(order_request_id: int = Query(None)):
    """Get all simulator replies, optionally filtered by order_request_id."""
    if order_request_id:
        return get_replies_for_order(order_request_id)
    return get_all_replies()


@router.get("/order-request-id")
def get_order_request_id(session_id: str = Query(...)):
    """
    Get the first order_request_id for a given session_id.
    Called by React frontend to get the correct ID before posting a reply.
    """
    db_path = os.getenv("DATABASE_PATH", "database/inventory.db")
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur  = conn.cursor()
        cur.execute(
            "SELECT id FROM order_requests WHERE session_id=? ORDER BY id ASC LIMIT 1",
            (session_id,)
        )
        row = cur.fetchone()
        conn.close()
        if row:
            return {"order_request_id": row["id"], "session_id": session_id}
        raise HTTPException(
            status_code=404,
            detail=f"No order request found for session {session_id}. "
                   "Make sure the agent has reached 'requests_sent' status."
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
