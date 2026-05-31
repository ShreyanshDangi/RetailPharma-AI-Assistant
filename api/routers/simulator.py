"""
api/routers/simulator.py
==========================
The dummy wholesaler reply simulator.

This is the endpoint YOU post to manually to simulate a wholesaler
replying to an order request. The M4 agent polls the DB for these replies.

Endpoints:
  POST /api/simulator/wholesaler-reply   → YOU post a reply here
  GET  /api/simulator/replies            → see all replies (for debugging)
  GET  /api/simulator/replies/{order_id} → replies for a specific order

HOW TO USE DURING DEVELOPMENT:
  1. M4 agent sends order requests and starts polling (waiting for replies)
  2. Open a new terminal or use curl/Postman/Swagger
  3. POST to this endpoint with the wholesaler's "reply"
  4. M4 agent detects the reply within 10 seconds and proceeds

Example curl command:
  curl -X POST http://localhost:8000/api/simulator/wholesaler-reply \\
    -H "Content-Type: application/json" \\
    -d '{
      "wholesaler_id": 1,
      "order_request_id": 7,
      "medicine_name": "Azithral 500 Tablet",
      "available": true,
      "quantity": 10,
      "price": 98.0,
      "message": "haan bhai available hai, 10 strip, 98 rupaye each"
    }'

Mounted in api/main.py
"""

from fastapi import APIRouter, HTTPException, Query
from modules.m3_wholesaler.crud import save_reply, get_all_replies, get_replies_for_order
from modules.m3_wholesaler.models import (
    SimulatorReplyRequest,
    WholesalerReply,
    WholesalerReplyListResponse,
)

router = APIRouter(prefix="/api/simulator", tags=["Wholesaler Simulator (YOU reply here)"])


@router.post("/wholesaler-reply", response_model=WholesalerReply, status_code=201)
def post_reply(data: SimulatorReplyRequest):
    """
    POST a simulated wholesaler reply here.

    YOU fill this in to simulate a wholesaler responding to an order request.
    The M4 agent polls the DB for these replies every 10 seconds.

    Steps:
      1. Start an order via POST /api/agent/order
      2. Note the order_request_id returned
      3. POST here with that order_request_id to simulate the wholesaler replying
      4. M4 agent will detect it within 10 seconds

    The `message` field should be a realistic reply — Gemini will parse it:
      - "haan hai, 2 box available, 150rs per strip"
      - "available hai, 500mg, 98 rupaye each, 10 strip ready"
      - "nahi hai filhal, kal aa jayega"
    """
    reply = save_reply(data)
    return reply


@router.get("/replies", response_model=WholesalerReplyListResponse)
def all_replies():
    """
    See all wholesaler replies saved so far.
    Useful for debugging — check if your POST arrived correctly.
    """
    return get_all_replies()


@router.get("/replies/{order_request_id}", response_model=list[WholesalerReply])
def replies_for_order(order_request_id: int):
    """
    See all available replies for a specific order request.
    M4 agent calls this internally during polling.

    Example:
      /api/simulator/replies/7
    """
    replies = get_replies_for_order(order_request_id)
    return replies
