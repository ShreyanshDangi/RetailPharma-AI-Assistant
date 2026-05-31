"""
modules/m3_wholesaler/models.py
=================================
Pydantic schemas for the Wholesaler Mapping module.

Used by:
  - M3 crud.py and mapper.py
  - M4 agent nodes (reads WholesalerResult to know who to contact)
  - M5 order placer (reads WholesalerReply for price + availability)
  - API routers/wholesalers.py and routers/simulator.py
"""

from pydantic import BaseModel, Field
from typing import Optional


# ─────────────────────────────────────────────────────────────
# WHOLESALER — core entity
# ─────────────────────────────────────────────────────────────

class WholesalerAddRequest(BaseModel):
    """Body for POST /api/wholesalers/add"""
    name:            str       = Field(..., description="Wholesaler shop name")
    address:         str       = Field("",  description="Full address")
    whatsapp_number: str       = Field(..., description="WhatsApp number e.g. +919876543210")
    email:           str       = Field("",  description="Email (optional)")
    companies:       list[str] = Field(..., description="Manufacturer names this wholesaler stocks")

    model_config = {
        "json_schema_extra": {
            "example": {
                "name":            "Sharma Medical Wholesale",
                "address":         "12, Nehru Market, Jaipur",
                "whatsapp_number": "+919876543210",
                "email":           "sharma@example.com",
                "companies":       ["Micro Labs Ltd", "Cipla Ltd"],
            }
        }
    }


class WholesalerResult(BaseModel):
    """
    A single wholesaler — returned by search and mapping functions.
    This is what M4 receives when it asks 'who stocks this medicine?'
    """
    id:              int
    name:            str
    address:         str
    whatsapp_number: str
    email:           str
    is_active:       bool
    companies:       list[str]   # manufacturer names they stock


class WholesalerListResponse(BaseModel):
    """Returned by GET /api/wholesalers/all"""
    wholesalers: list[WholesalerResult]
    total:       int


# ─────────────────────────────────────────────────────────────
# MEDICINE → WHOLESALER MAPPING
# ─────────────────────────────────────────────────────────────

class MedicineWholesalerResponse(BaseModel):
    """
    Returned by get_wholesalers_for_medicine().
    M4 reads this to decide which wholesalers to send order requests to.

    Flow: medicine_name → M1 ChromaDB → manufacturer → wholesaler DB lookup
    """
    medicine_name:     str
    manufacturer:      str               # resolved from M1 search
    wholesalers:       list[WholesalerResult]
    total_wholesalers: int
    message:           str               # e.g. "3 wholesalers found for Micro Labs Ltd"


# ─────────────────────────────────────────────────────────────
# SIMULATOR — YOU post this to simulate a wholesaler replying
# ─────────────────────────────────────────────────────────────

class SimulatorReplyRequest(BaseModel):
    """
    Body for POST /api/simulator/wholesaler-reply

    YOU post this manually to simulate a wholesaler replying to the agent.
    The M4 agent is polling the DB for these replies every 10 seconds.

    Write `message` as a realistic Hindi/Hinglish text — Gemini in M4 parses it.
    Examples:
      "haan hai, 2 box available hai, 150 rupaye per strip"
      "nahi hai aaj, kal aa jayega"
      "available hai 500mg wala, 10 box de sakte hain, 98rs each"
    """
    wholesaler_id:    int   = Field(..., description="ID from /api/wholesalers/all")
    order_request_id: int   = Field(..., description="Session ID from M4 order request")
    medicine_name:    str   = Field(..., description="Medicine being ordered")
    available:        bool  = Field(..., description="Is the medicine available?")
    quantity:         int   = Field(0,   description="Units/boxes available")
    price:            float = Field(0.0, description="Price per unit in INR")
    message:          str   = Field("",  description="Raw reply in Hindi/Hinglish/English")

    model_config = {
        "json_schema_extra": {
            "example": {
                "wholesaler_id":    1,
                "order_request_id": 7,
                "medicine_name":    "Azithral 500 Tablet",
                "available":        True,
                "quantity":         10,
                "price":            98.0,
                "message":          "haan bhai, Azithral 500 available hai. 10 strip de sakte hain. 98 rupaye per strip.",
            }
        }
    }


class WholesalerReply(BaseModel):
    """
    A reply stored in the DB after YOU post to the simulator.
    M4 reads these when polling for responses.
    M5 reads price/quantity from the first valid reply.
    """
    id:               int
    wholesaler_id:    int
    wholesaler_name:  str    # joined from wholesalers table
    order_request_id: int
    medicine_name:    str
    available:        bool
    quantity:         int
    price:            float
    raw_message:      str
    replied_at:       str


class WholesalerReplyListResponse(BaseModel):
    """Returned by GET /api/simulator/replies"""
    replies: list[WholesalerReply]
    total:   int
