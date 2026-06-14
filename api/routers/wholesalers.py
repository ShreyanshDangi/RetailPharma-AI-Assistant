"""
api/routers/wholesalers.py
REPLACE your existing wholesalers.py with this file.
Adds PUT /api/wholesalers/update/{id} for React frontend.
"""

from fastapi import APIRouter, HTTPException, Query
from modules.m3_wholesaler.crud import (
    add_wholesaler, get_all_wholesalers, get_wholesaler_by_id,
    get_wholesalers_by_company, delete_wholesaler,
)
from modules.m3_wholesaler.mapper import get_wholesalers_for_medicine
from modules.m3_wholesaler.models import (
    WholesalerAddRequest, WholesalerResult,
    WholesalerListResponse, MedicineWholesalerResponse,
)
from pydantic import BaseModel
import sqlite3, os

router = APIRouter(prefix="/api/wholesalers", tags=["Wholesaler Mapping"])


class WholesalerUpdateRequest(BaseModel):
    name:            str
    address:         str = ""
    whatsapp_number: str
    email:           str = ""
    companies:       list[str]


@router.post("/add", response_model=WholesalerResult, status_code=201)
def add(data: WholesalerAddRequest):
    return add_wholesaler(data)


@router.get("/all", response_model=WholesalerListResponse)
def list_all():
    return get_all_wholesalers()


@router.get("/by-company", response_model=list[WholesalerResult])
def by_company(company: str = Query(...)):
    results = get_wholesalers_by_company(company)
    if not results:
        raise HTTPException(status_code=404,
            detail=f"No wholesalers found for '{company}'.")
    return results


@router.get("/for-medicine", response_model=MedicineWholesalerResponse)
def for_medicine(name: str = Query(...)):
    return get_wholesalers_for_medicine(name)


@router.put("/update/{wholesaler_id}")
def update(wholesaler_id: int, data: WholesalerUpdateRequest):
    """Update wholesaler in place — no delete/re-add needed."""
    db_path = os.getenv("DATABASE_PATH", "database/inventory.db")
    conn    = sqlite3.connect(db_path)
    cur     = conn.cursor()

    cur.execute("SELECT id FROM wholesalers WHERE id=?", (wholesaler_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404,
            detail=f"Wholesaler {wholesaler_id} not found")

    cur.execute(
        "UPDATE wholesalers SET name=?, address=?, whatsapp_number=?, email=? WHERE id=?",
        (data.name, data.address, data.whatsapp_number, data.email, wholesaler_id)
    )
    cur.execute(
        "DELETE FROM wholesaler_companies WHERE wholesaler_id=?",
        (wholesaler_id,)
    )
    for company in data.companies:
        company = company.strip()
        if company:
            cur.execute(
                "INSERT INTO wholesaler_companies (wholesaler_id, company_name) VALUES (?,?)",
                (wholesaler_id, company)
            )

    conn.commit()
    conn.close()
    return {"updated": True, "wholesaler_id": wholesaler_id, "name": data.name}


@router.get("/{wholesaler_id}", response_model=WholesalerResult)
def get_one(wholesaler_id: int):
    w = get_wholesaler_by_id(wholesaler_id)
    if not w:
        raise HTTPException(status_code=404,
            detail=f"Wholesaler {wholesaler_id} not found")
    return w


@router.delete("/{wholesaler_id}")
def delete(wholesaler_id: int):
    """Delete wholesaler — removes related records first to avoid FK errors."""
    db_path = os.getenv("DATABASE_PATH", "database/inventory.db")
    conn    = sqlite3.connect(db_path)
    cur     = conn.cursor()
    cur.execute("DELETE FROM wholesaler_companies WHERE wholesaler_id=?", (wholesaler_id,))
    cur.execute("DELETE FROM wholesaler_replies WHERE wholesaler_id=?",   (wholesaler_id,))
    cur.execute("DELETE FROM wholesalers WHERE id=?",                      (wholesaler_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    if not deleted:
        raise HTTPException(status_code=404,
            detail=f"Wholesaler {wholesaler_id} not found")
    return {"deleted": True, "wholesaler_id": wholesaler_id}
