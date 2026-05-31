"""
modules/m8_notifications/models.py
=====================================
Pydantic schemas for the Notifications module.

Used by:
  - M8 whatsapp.py and alerts.py
  - API routers/notifications.py
"""

from pydantic import BaseModel, Field
from typing import Optional


class NotificationLog(BaseModel):
    """
    A single notification entry stored in the DB.
    Every notification (sent or simulated) is logged here.
    """
    id:         int
    type:       str    # wholesaler_replied | order_confirmed | expiry_alert | low_stock
    message:    str
    sent_via:   str    # log | twilio
    status:     str    # sent | failed
    created_at: str


class NotificationLogResponse(BaseModel):
    """Returned by GET /api/notify/logs"""
    logs:  list[NotificationLog]
    total: int


class TestNotifyRequest(BaseModel):
    """Body for POST /api/notify/test"""
    message: str = Field(..., description="Test message to send to yourself")

    model_config = {
        "json_schema_extra": {
            "example": {
                "message": "Test notification from PharmAI"
            }
        }
    }


class NotifyResponse(BaseModel):
    """Generic response for all notification sends."""
    sent:    bool
    via:     str     # log | twilio
    message: str
    detail:  str
