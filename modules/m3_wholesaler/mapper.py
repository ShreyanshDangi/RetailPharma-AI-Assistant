"""
modules/m3_wholesaler/mapper.py
=================================
The core mapping logic of M3:
  medicine_name → M1 ChromaDB search → manufacturer → wholesaler DB lookup

This is the function M4 calls to get the list of wholesalers to contact.

Public functions:
  get_wholesalers_for_medicine(medicine_name) → MedicineWholesalerResponse
  get_wholesalers_for_medicine_by_manufacturer(manufacturer) → list[WholesalerResult]

Called by:
  - modules/m4_agent/nodes.py → find_wholesalers_node
  - GET /api/wholesalers/for-medicine?name=Azithral+500
"""

from modules.m3_wholesaler.crud import get_wholesalers_by_company
from modules.m3_wholesaler.models import MedicineWholesalerResponse, WholesalerResult
from modules.m1_knowledge_base.search import get_manufacturer_for_medicine, search_medicine


def get_wholesalers_for_medicine(medicine_name: str) -> MedicineWholesalerResponse:
    """
    Full pipeline: medicine name → manufacturer → wholesalers list.

    Step 1: Call M1 ChromaDB to find the manufacturer of this medicine
    Step 2: Query wholesaler_companies table for that manufacturer
    Step 3: Return matching wholesalers with contact details

    Args:
        medicine_name: any medicine name — brand, salt, partial
                       e.g. "Azithral 500", "azithromycin", "Dolo"

    Returns:
        MedicineWholesalerResponse with:
          - resolved manufacturer name
          - list of WholesalerResult (name, whatsapp, companies)
          - human-readable message

    Called by M4's find_wholesalers_node.

    Example:
        result = get_wholesalers_for_medicine("Azithral 500")
        # manufacturer = "Alembic Pharmaceuticals Ltd"
        # wholesalers = [Rajasthan Pharma Distributors, ...]
        for w in result.wholesalers:
            print(f"Contact: {w.name} on {w.whatsapp_number}")
    """
    # ── Step 1: Resolve manufacturer from M1 ──────────────────
    manufacturer = get_manufacturer_for_medicine(medicine_name)

    if not manufacturer:
        # M1 could not confidently identify the medicine
        # Fall back to searching by the name directly against company names
        return MedicineWholesalerResponse(
            medicine_name      = medicine_name,
            manufacturer       = "Unknown",
            wholesalers        = [],
            total_wholesalers  = 0,
            message            = (
                f"Could not identify manufacturer for '{medicine_name}'. "
                f"Try searching by salt name or check the medicine name spelling."
            ),
        )

    # ── Step 2: Find wholesalers who stock this manufacturer ───
    wholesalers = get_wholesalers_by_company(manufacturer)

    # ── Step 3: Build response ────────────────────────────────
    if wholesalers:
        message = (
            f"{len(wholesalers)} wholesaler{'s' if len(wholesalers) > 1 else ''} "
            f"found for {manufacturer}"
        )
    else:
        message = (
            f"No wholesalers found for {manufacturer}. "
            f"Add wholesalers via /api/wholesalers/add or database/seed_wholesalers.py"
        )

    return MedicineWholesalerResponse(
        medicine_name      = medicine_name,
        manufacturer       = manufacturer,
        wholesalers        = wholesalers,
        total_wholesalers  = len(wholesalers),
        message            = message,
    )


def get_wholesalers_for_manufacturer(manufacturer: str) -> list[WholesalerResult]:
    """
    Direct lookup by manufacturer name (skips M1 search step).
    Used when the manufacturer is already known.

    Called by GET /api/wholesalers/by-company?company=Micro+Labs
    """
    return get_wholesalers_by_company(manufacturer)


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("── M3 Mapper test ─────────────────────────────────────")
    print("(Requires ChromaDB to be loaded — first run takes ~3s)\n")

    test_medicines = [
        "Azithral 500",
        "Dolo 650",
        "paracetamol fever",
        "metformin diabetes",
        "omeprazole acidity",
        "NonExistentDrugXYZ",
    ]

    for med in test_medicines:
        result = get_wholesalers_for_medicine(med)
        print(f"Medicine : '{med}'")
        print(f"  Manufacturer  : {result.manufacturer}")
        print(f"  Wholesalers   : {result.total_wholesalers}")
        for w in result.wholesalers:
            print(f"    → {w.name} | {w.whatsapp_number}")
        print(f"  Message       : {result.message}")
        print()
