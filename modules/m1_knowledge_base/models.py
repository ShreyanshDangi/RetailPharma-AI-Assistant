"""
modules/m1_knowledge_base/models.py
====================================
Pydantic schemas for the Medicine Knowledge Base.
These are the data shapes that M1 returns to other modules.

Used by:
  - M1 search.py (returns these shapes)
  - M3 mapper.py (reads manufacturer from MedicineResult)
  - M4 agent nodes (reads medicine_id, manufacturer)
  - M6 prescription checker (validates medicine names)
  - API routers/medicines.py (HTTP response models)
"""

from pydantic import BaseModel
from typing import Optional


class MedicineResult(BaseModel):
    """
    A single medicine returned from a search.
    This is what every other module receives when it asks M1 about a medicine.
    """
    medicine_id:      str            # e.g. "MED00042"
    brand_name:       str            # e.g. "Dolo 650 Tablet"
    salt_composition: str            # e.g. "Paracetamol (650mg)"
    manufacturer:     str            # e.g. "Micro Labs Ltd"
    category:         str            # e.g. "Analgesic/NSAID"
    schedule_type:    str            # H | H1 | X | OTC
    uses:             str            # short description of uses
    similarity_score: float          # 0.0 to 100.0 — how close the match is


class SearchResponse(BaseModel):
    """
    Full response returned by the /api/medicines/search endpoint.
    """
    query:   str
    results: list[MedicineResult]
    total:   int


class MedicineDetailResponse(BaseModel):
    """
    Used when fetching a single medicine by its ID.
    """
    medicine_id:      str
    brand_name:       str
    salt_composition: str
    manufacturer:     str
    category:         str
    schedule_type:    str
    uses:             str


class CompanySearchResult(BaseModel):
    """
    Used by M3 when it only needs the manufacturer name from a medicine search.
    M3 calls search_medicine() and reads just the manufacturer field.
    """
    medicine_id:  str
    brand_name:   str
    manufacturer: str
    score:        float
