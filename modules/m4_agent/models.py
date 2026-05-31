"""
modules/m4_agent/models.py
============================
Pydantic schemas for the Agentic AI Ordering System.

Used by:
  - M4 graph.py and nodes.py  (AgentState is the LangGraph state dict)
  - M5 order_placer.py        (reads winner details for order confirmation)
  - M7 dashboard              (reads OrderSessionStatus for live tracker)
  - API routers/agent.py      (HTTP request/response models)
"""

from pydantic import BaseModel, Field
from typing import Optional


# ─────────────────────────────────────────────────────────────
# LANGGRAPH STATE — passed between every node in the graph
# This is the shared notepad the agent carries through each step
# ─────────────────────────────────────────────────────────────

class AgentState(BaseModel):
    """
    The complete state dict passed between all LangGraph nodes.
    Every node reads some fields and writes back updated fields.
    LangGraph merges outputs automatically using TypedDict under the hood,
    but we use Pydantic here for validation clarity.
    """
    # ── Input (set at graph start) ────────────────────────────
    medicine_name:    str = ""
    quantity:         int = 0
    session_id:       str = ""   # unique ID for this ordering session

    # ── Node 1: check_stock_node ──────────────────────────────
    stock_found:    bool = False
    stock_quantity: int  = 0

    # ── Node 2: find_wholesalers_node ─────────────────────────
    manufacturer:     str  = ""
    wholesalers:      list = []   # list of WholesalerResult as dicts
    wholesaler_count: int  = 0

    # ── Node 3: send_requests_node ────────────────────────────
    order_request_ids: list = []   # DB row ids — one per wholesaler
    requests_sent:     int  = 0

    # ── Node 4: wait_for_reply_node ───────────────────────────
    first_reply:   Optional[dict] = None   # raw WholesalerReply dict
    poll_attempts: int            = 0
    timed_out:     bool           = False

    # ── Node 5: parse_reply_node ──────────────────────────────
    parsed_available: bool  = False
    parsed_quantity:  int   = 0
    parsed_price:     float = 0.0
    parsed_date:      str   = ""

    # ── Node 6: flag_first_responder_node ─────────────────────
    winner_wholesaler_id:    int   = 0
    winner_wholesaler_name:  str   = ""
    winner_price:            float = 0.0
    winner_order_request_id: int   = 0

    # ── Final status ──────────────────────────────────────────
    status: str = "pending"
    # pending | in_stock | no_wholesalers | requests_sent
    # reply_received | order_ready | timed_out | error

    error_message: str = ""

    class Config:
        arbitrary_types_allowed = True


# ─────────────────────────────────────────────────────────────
# HTTP REQUEST MODEL
# ─────────────────────────────────────────────────────────────

class OrderRequest(BaseModel):
    """Body for POST /api/agent/order"""
    medicine_name: str = Field(..., description="Medicine to order")
    quantity:      int = Field(..., ge=1, description="Number of units needed")

    model_config = {
        "json_schema_extra": {
            "example": {
                "medicine_name": "Azithral 500 Tablet",
                "quantity":      10,
            }
        }
    }


# ─────────────────────────────────────────────────────────────
# HTTP RESPONSE MODELS
# ─────────────────────────────────────────────────────────────

class OrderStartResponse(BaseModel):
    """
    Returned immediately when POST /api/agent/order is called.
    Agent runs in background — poll status_url with session_id.
    """
    session_id:    str
    medicine_name: str
    quantity:      int
    message:       str
    status_url:    str


class OrderSessionStatus(BaseModel):
    """
    Returned by GET /api/agent/status/{session_id}
    M7 dashboard polls this every 5 seconds for the live tracker.
    """
    session_id:             str
    medicine_name:          str
    quantity:               int
    status:                 str
    manufacturer:           str
    wholesalers_contacted:  int
    poll_attempts:          int
    timed_out:              bool
    winner_wholesaler_name: str
    winner_price:           float
    winner_order_request_id: int
    step_message:           str   # human-readable current step
    error_message:          str


class ParsedReply(BaseModel):
    """
    Gemini's structured extraction from a raw Hindi/Hinglish reply.
    Used internally by reply_parser.py.
    """
    available:      bool
    quantity:       int
    price_per_unit: float
    expected_date:  str
    confidence:     str   # high | medium | low
    notes:          str
