"""
modules/m4_agent/reply_parser.py
===================================
Uses Gemini Flash to parse raw wholesaler replies into structured data.

Wholesalers reply in Hindi, Hinglish, or broken English. Examples:
  "haan hai, 2 box available hai, 150 rupaye per strip"
  "nahi hai aaj, kal aa jayega"
  "available 500mg wala, 98rs each, 10 box"
  "yes available, price 120, qty 5 box"

Gemini reads all of these and extracts:
  available, quantity, price_per_unit, expected_date

Called by:
  - modules/m4_agent/nodes.py → parse_reply_node
"""

import os
import json
import re
import google.generativeai as genai
from dotenv import load_dotenv
from modules.m4_agent.models import ParsedReply

load_dotenv()

# ── configure Gemini ─────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
genai.configure(api_key=GEMINI_API_KEY)
_model = genai.GenerativeModel("gemini-1.5-flash")

# ── system prompt for reply parsing ──────────────────────────
PARSE_PROMPT = """You are a pharmacy assistant helping parse wholesaler replies.

A medicine wholesaler sent this reply to an order request:
"{message}"

Medicine being ordered: {medicine_name}

Extract the following information from this reply:
1. available: Is the medicine available? (true/false)
2. quantity: How many units/strips/boxes are available? (integer, 0 if unavailable)
3. price_per_unit: Price per unit/strip in INR (float, 0 if not mentioned)
4. expected_date: When will it be available? (string like "tomorrow", "2025-06-01", or "" if not mentioned)
5. confidence: How confident are you? (high/medium/low)
6. notes: Any other important info from the reply (string)

Rules:
- Treat "haan", "yes", "available", "hai" as available=true
- Treat "nahi", "no", "nahi hai", "out of stock" as available=false
- Extract numbers for price (rs, rupaye, rupees, INR all mean price)
- If price is unclear, set to 0
- If quantity is unclear, set to 0
- Reply ONLY with a JSON object, nothing else

Example output:
{{"available": true, "quantity": 10, "price_per_unit": 98.0, "expected_date": "", "confidence": "high", "notes": "500mg variant available"}}
"""


def parse_wholesaler_reply(raw_message: str, medicine_name: str) -> ParsedReply:
    """
    Parse a raw wholesaler reply using Gemini Flash.

    Args:
        raw_message:   The raw reply text from the wholesaler
                       (Hindi, Hinglish, English — any format)
        medicine_name: The medicine being ordered (for context)

    Returns:
        ParsedReply with structured fields

    Examples:
        parse_wholesaler_reply(
            "haan bhai available hai, 10 strip, 98 rupaye each",
            "Azithral 500"
        )
        # ParsedReply(available=True, quantity=10, price_per_unit=98.0, ...)

        parse_wholesaler_reply(
            "nahi hai filhal, kal aa jayega",
            "Dolo 650"
        )
        # ParsedReply(available=False, quantity=0, price_per_unit=0, ...)

    Called by: nodes.py → parse_reply_node
    """
    if not raw_message or not raw_message.strip():
        return _fallback_parse(raw_message)

    if not GEMINI_API_KEY:
        print("[M4 Parser] WARNING: No GEMINI_API_KEY — using rule-based fallback parser")
        return _fallback_parse(raw_message)

    try:
        prompt = PARSE_PROMPT.format(
            message=raw_message,
            medicine_name=medicine_name,
        )

        response = _model.generate_content(prompt)
        text     = response.text.strip()

        # Strip markdown code fences if Gemini adds them
        text = re.sub(r"```json\s*", "", text)
        text = re.sub(r"```\s*",     "", text)
        text = text.strip()

        data = json.loads(text)

        return ParsedReply(
            available      = bool(data.get("available", False)),
            quantity       = int(data.get("quantity", 0)),
            price_per_unit = float(data.get("price_per_unit", 0.0)),
            expected_date  = str(data.get("expected_date", "")),
            confidence     = str(data.get("confidence", "medium")),
            notes          = str(data.get("notes", "")),
        )

    except json.JSONDecodeError as e:
        print(f"[M4 Parser] Gemini returned non-JSON: {text[:100]} — using fallback")
        return _fallback_parse(raw_message)

    except Exception as e:
        print(f"[M4 Parser] Gemini error: {e} — using fallback")
        return _fallback_parse(raw_message)


def _fallback_parse(message: str) -> ParsedReply:
    """
    Rule-based fallback parser when Gemini is unavailable.
    Handles the most common Hindi/Hinglish patterns.
    Used during development when GEMINI_API_KEY is not set.
    """
    msg_lower = message.lower()

    # ── availability ──────────────────────────────────────────
    unavailable_keywords = ["nahi", "nhi", "no ", "not available", "out of stock",
                            "nahi hai", "nahin", "stock nahi"]
    available_keywords   = ["haan", "han", "yes", "available", "hai", "milega",
                            "de sakte", "h ", "available hai"]

    available = False
    if any(k in msg_lower for k in unavailable_keywords):
        available = False
    elif any(k in msg_lower for k in available_keywords):
        available = True

    # ── price — look for numbers near rs/rupay/rupees ─────────
    price = 0.0
    price_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:rs|rupay|rupees|rupaye|inr|/-|₹)",
        msg_lower
    )
    if not price_match:
        # also try "rs 150" pattern
        price_match = re.search(
            r"(?:rs|rupay|rupees|rupaye|inr|₹)\s*(\d+(?:\.\d+)?)",
            msg_lower
        )
    if price_match:
        price = float(price_match.group(1))

    # ── quantity — look for numbers near box/strip/units ──────
    quantity = 0
    qty_match = re.search(
        r"(\d+)\s*(?:box|boxes|strip|strips|unit|units|pcs|pieces|tablet|tab)",
        msg_lower
    )
    if qty_match:
        quantity = int(qty_match.group(1))

    # ── expected date ─────────────────────────────────────────
    expected_date = ""
    if "kal" in msg_lower or "tomorrow" in msg_lower:
        expected_date = "tomorrow"
    elif "parso" in msg_lower or "day after" in msg_lower:
        expected_date = "day after tomorrow"

    return ParsedReply(
        available      = available,
        quantity       = quantity,
        price_per_unit = price,
        expected_date  = expected_date,
        confidence     = "low",   # fallback is less reliable
        notes          = "Parsed by fallback rule-based parser (Gemini unavailable)",
    )


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    test_replies = [
        ("haan bhai, Azithral 500 available hai. 10 strip de sakte hain. 98 rupaye per strip.",  "Azithral 500"),
        ("nahi hai filhal stock, kal aa jayega",                                                  "Dolo 650"),
        ("available hai, 5 box, price 150rs each",                                               "Metformin 500"),
        ("yes available 500mg, 8 strips, INR 110 per strip",                                     "Azithromycin"),
        ("2 box mil sakta hai, 120 rupaye per box, aaj shaam tak",                               "Pan 40"),
    ]

    print("── Reply Parser Test ─────────────────────────────────")
    print("(If GEMINI_API_KEY is set, uses Gemini. Else fallback.)\n")

    for message, medicine in test_replies:
        result = parse_wholesaler_reply(message, medicine)
        print(f"Message : '{message[:60]}...'")
        print(f"  Available : {result.available}")
        print(f"  Quantity  : {result.quantity}")
        print(f"  Price/unit: ₹{result.price_per_unit}")
        print(f"  Date      : {result.expected_date or 'not mentioned'}")
        print(f"  Confidence: {result.confidence}")
        print()
