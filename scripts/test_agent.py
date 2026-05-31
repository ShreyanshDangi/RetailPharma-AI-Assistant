"""
scripts/test_agent.py
======================
Manual end-to-end test for the M4 agent.

This simulates the full ordering flow WITHOUT the HTTP server:
  1. Runs the agent for a medicine not in your stock
  2. Waits 5 seconds then auto-posts a dummy wholesaler reply
  3. Agent detects the reply and completes

Run this to verify the full agent pipeline works before building M7.

Usage:
    cd pharma-retailer-ai
    python -m scripts.test_agent

What to expect:
    - Node 1: checks stock → not found
    - Node 2: finds wholesalers → lists them
    - Node 3: sends requests → logs WhatsApp messages
    - Node 4: waits for reply (auto-posted after 5 seconds by this script)
    - Node 5: Gemini parses the reply
    - Node 6: flags winner, marks order ready

After this test, check the DB:
    python database/verify_db.py
"""

import sys
import threading
import time
sys.path.insert(0, ".")

from modules.m3_wholesaler.crud import save_reply
from modules.m3_wholesaler.models import SimulatorReplyRequest
from modules.m4_agent.graph import run_agent, get_session_status
from modules.m2_inventory.crud import get_all_medicines

# ── CONFIG ─────────────────────────────────────────────────────
# Use a medicine that is NOT in your inventory
# Azithral 500 is not in the seed inventory (we have Dolo, Pan 40, etc.)
TEST_MEDICINE = "Azithral 500 Tablet"
TEST_QUANTITY = 10

# Simulate this wholesaler replying
REPLY_WHOLESALER_ID  = 2   # Rajasthan Pharma Distributors (stocks Alembic)
REPLY_MESSAGE        = "haan bhai, Azithral 500 available hai. 10 strip de sakte hain. 98 rupaye per strip. aaj shaam tak ready."
REPLY_AVAILABLE      = True
REPLY_QTY            = 10
REPLY_PRICE          = 98.0
AUTO_REPLY_AFTER_SEC = 8   # post the reply after this many seconds


def auto_reply_thread(order_request_id_holder: list):
    """
    Thread that waits a few seconds then posts a simulated reply.
    Mimics what you would do manually via the API during real use.
    """
    print(f"\n[Test] Auto-reply thread started. Will post reply in {AUTO_REPLY_AFTER_SEC}s...")
    time.sleep(AUTO_REPLY_AFTER_SEC)

    # We need the order_request_id from the agent
    # It's stored after Node 3 runs (send_requests)
    # Give it a moment to be available
    req_id = order_request_id_holder[0] if order_request_id_holder else 0

    if req_id == 0:
        print("[Test] WARNING: No order_request_id found yet. Posting reply with id=0.")
        print("[Test] This is OK for testing — the agent polls by session, not just req_id.")

    reply = SimulatorReplyRequest(
        wholesaler_id    = REPLY_WHOLESALER_ID,
        order_request_id = req_id,
        medicine_name    = TEST_MEDICINE,
        available        = REPLY_AVAILABLE,
        quantity         = REPLY_QTY,
        price            = REPLY_PRICE,
        message          = REPLY_MESSAGE,
    )
    saved = save_reply(reply)
    print(f"\n[Test] ✓ Auto-reply posted! Reply ID: {saved.id}")
    print(f"[Test] Wholesaler: {saved.wholesaler_name}")
    print(f"[Test] Message: '{REPLY_MESSAGE[:80]}'")


def main():
    print("=" * 60)
    print(" M4 Agent — End-to-End Test")
    print("=" * 60)

    # Show current inventory
    inv = get_all_medicines()
    print(f"\nYour inventory ({inv.total} medicines):")
    for item in inv.items:
        print(f"  {'✓' if not item.is_expired else '✗'} {item.medicine_name} (qty:{item.quantity})")

    print(f"\nTesting with: '{TEST_MEDICINE}' (should NOT be in inventory)")
    print(f"Quantity needed: {TEST_QUANTITY}")
    print("-" * 60)

    # Holder for order_request_ids (shared between threads)
    order_request_id_holder = [0]

    # Start the auto-reply thread
    # In real use, YOU would post to /api/simulator/wholesaler-reply manually
    reply_thread = threading.Thread(
        target=auto_reply_thread,
        args=(order_request_id_holder,),
        daemon=True,
    )
    reply_thread.start()

    # Run the agent (blocking)
    final_state = run_agent(TEST_MEDICINE, TEST_QUANTITY)

    print("\n" + "=" * 60)
    print(" FINAL AGENT STATE")
    print("=" * 60)
    print(f"  Status          : {final_state.get('status')}")
    print(f"  Medicine        : {final_state.get('medicine_name')}")
    print(f"  Manufacturer    : {final_state.get('manufacturer')}")
    print(f"  Wholesalers found: {final_state.get('wholesaler_count')}")
    print(f"  Requests sent   : {final_state.get('requests_sent')}")
    print(f"  Order req IDs   : {final_state.get('order_request_ids')}")
    print(f"  Poll attempts   : {final_state.get('poll_attempts')}")
    print(f"  Timed out       : {final_state.get('timed_out')}")
    print(f"  Winner          : {final_state.get('winner_wholesaler_name')}")
    print(f"  Winner price    : ₹{final_state.get('winner_price')}/unit")
    print(f"  Winner req ID   : {final_state.get('winner_order_request_id')}")
    print(f"  Parsed available: {final_state.get('parsed_available')}")
    print(f"  Parsed price    : ₹{final_state.get('parsed_price')}")

    status = final_state.get("status")
    if status == "order_ready":
        print(f"\n✓ SUCCESS — Order is ready!")
        print(f"  Next step: POST /api/orders/confirm/{final_state.get('winner_order_request_id')}")
        print(f"  This will generate the PDF purchase order (M5).")
    elif status == "in_stock":
        print(f"\n✓ Medicine is already in stock — no order needed.")
    elif status == "no_wholesalers":
        print(f"\n✗ No wholesalers found. Add wholesalers to the DB.")
    elif status == "timed_out":
        print(f"\n✗ Timed out. No reply received.")
    else:
        print(f"\n? Unknown status: {status}")

    print("=" * 60)


if __name__ == "__main__":
    main()
