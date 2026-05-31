"""
modules/m4_agent/graph.py
===========================
Builds and runs the LangGraph StateGraph for the ordering agent.
Fixed to accept a pre-generated session_id from the API router.
"""

import uuid
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

from modules.m4_agent.nodes import (
    check_stock_node,
    find_wholesalers_node,
    send_requests_node,
    wait_for_reply_node,
    parse_reply_node,
    flag_first_responder_node,
)
from modules.m4_agent.models import OrderSessionStatus

# In-memory session store — keyed by session_id
_sessions: dict[str, dict] = {}


class GraphState(TypedDict, total=False):
    medicine_name:           str
    quantity:                int
    session_id:              str
    stock_found:             bool
    stock_quantity:          int
    manufacturer:            str
    wholesalers:             list
    wholesaler_count:        int
    order_request_ids:       list
    requests_sent:           int
    first_reply:             Optional[dict]
    poll_attempts:           int
    timed_out:               bool
    parsed_available:        bool
    parsed_quantity:         int
    parsed_price:            float
    parsed_date:             str
    winner_wholesaler_id:    int
    winner_wholesaler_name:  str
    winner_price:            float
    winner_order_request_id: int
    status:                  str
    error_message:           str


# ── Conditional edge functions ────────────────────────────────

def after_stock_check(state: GraphState) -> str:
    if state.get("status") == "in_stock":
        return "end_in_stock"
    return "find_wholesalers"


def after_find_wholesalers(state: GraphState) -> str:
    if state.get("status") == "no_wholesalers":
        return "end_no_wholesalers"
    return "send_requests"


def after_wait_for_reply(state: GraphState) -> str:
    if state.get("timed_out"):
        return "end_timed_out"
    return "parse_reply"


# ── Build graph ───────────────────────────────────────────────

def _build_graph() -> StateGraph:
    graph = StateGraph(GraphState)

    graph.add_node("check_stock",          check_stock_node)
    graph.add_node("find_wholesalers",     find_wholesalers_node)
    graph.add_node("send_requests",        send_requests_node)
    graph.add_node("wait_for_reply",       wait_for_reply_node)
    graph.add_node("parse_reply",          parse_reply_node)
    graph.add_node("flag_first_responder", flag_first_responder_node)

    graph.set_entry_point("check_stock")

    graph.add_conditional_edges(
        "check_stock", after_stock_check,
        {"end_in_stock": END, "find_wholesalers": "find_wholesalers"},
    )
    graph.add_conditional_edges(
        "find_wholesalers", after_find_wholesalers,
        {"end_no_wholesalers": END, "send_requests": "send_requests"},
    )
    graph.add_edge("send_requests", "wait_for_reply")
    graph.add_conditional_edges(
        "wait_for_reply", after_wait_for_reply,
        {"end_timed_out": END, "parse_reply": "parse_reply"},
    )
    graph.add_edge("parse_reply",          "flag_first_responder")
    graph.add_edge("flag_first_responder", END)

    return graph.compile()


_agent = _build_graph()


# ── PUBLIC: run_agent ─────────────────────────────────────────

def run_agent(medicine_name: str, quantity: int, session_id: str = None) -> dict:
    """
    Run the full ordering agent.
    Accepts an optional pre-generated session_id from the API router.
    If not provided, generates one here.
    """
    if not session_id:
        session_id = str(uuid.uuid4())[:12]

    initial_state: GraphState = {
        "medicine_name":           medicine_name,
        "quantity":                quantity,
        "session_id":              session_id,
        "stock_found":             False,
        "stock_quantity":          0,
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
        "status":                  "pending",
        "error_message":           "",
    }

    # Update the pre-registered session with initial state
    _sessions[session_id] = initial_state

    print(f"\n[M4 Agent] Starting session {session_id}")
    print(f"[M4 Agent] Medicine: {medicine_name} | Qty: {quantity}\n")

    final_state = _agent.invoke(initial_state)

    # Update session with final state
    _sessions[session_id] = final_state

    print(f"\n[M4 Agent] Session {session_id} complete — status: {final_state.get('status')}")
    return final_state


# ── PUBLIC: get_session_status ────────────────────────────────

def get_session_status(session_id: str) -> OrderSessionStatus | None:
    """Get current status of a session. Called by M7 every 5 seconds."""
    state = _sessions.get(session_id)
    if not state:
        return None

    status = state.get("status", "pending")

    step_messages = {
        "pending":        "Checking your inventory...",
        "in_stock":       f"In stock! You have {state.get('stock_quantity', 0)} units. No order needed.",
        "no_wholesalers": f"No wholesalers found for {state.get('manufacturer', 'this medicine')}.",
        "requests_sent":  f"Requests sent to {state.get('requests_sent', 0)} wholesaler(s). Waiting for replies — use the simulator panel below to send a reply.",
        "reply_received": "Reply received! Parsing with Gemini AI...",
        "order_ready":    f"Order ready! Winner: {state.get('winner_wholesaler_name', '')} at Rs {state.get('winner_price', 0)}/unit. Click Confirm Order.",
        "timed_out":      "No reply received within 10 minutes. Try again or contact wholesalers manually.",
        "error":          f"Error: {state.get('error_message', 'Unknown error')}",
    }

    return OrderSessionStatus(
        session_id              = session_id,
        medicine_name           = state.get("medicine_name", ""),
        quantity                = state.get("quantity", 0),
        status                  = status,
        manufacturer            = state.get("manufacturer", ""),
        wholesalers_contacted   = state.get("requests_sent", 0),
        poll_attempts           = state.get("poll_attempts", 0),
        timed_out               = state.get("timed_out", False),
        winner_wholesaler_name  = state.get("winner_wholesaler_name", ""),
        winner_price            = state.get("winner_price", 0.0),
        winner_order_request_id = state.get("winner_order_request_id", 0),
        step_message            = step_messages.get(status, "Processing..."),
        error_message           = state.get("error_message", ""),
    )


def get_all_sessions() -> list[dict]:
    """Return all sessions (for debug endpoint)."""
    return [
        {
            "session_id":    sid,
            "medicine_name": s.get("medicine_name"),
            "status":        s.get("status"),
            "requests_sent": s.get("requests_sent", 0),
        }
        for sid, s in _sessions.items()
    ]
