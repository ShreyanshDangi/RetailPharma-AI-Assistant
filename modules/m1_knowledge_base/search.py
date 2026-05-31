"""
modules/m1_knowledge_base/search.py
=====================================
Core search logic for the Medicine Knowledge Base.

This is the ONE file that all other modules import from M1.
It opens the ChromaDB collection and exposes two functions:

  search_medicine(query, top_k)
      → returns List[MedicineResult]
      → used by: M3, M4, M6, API router

  get_manufacturer_for_medicine(medicine_name)
      → returns just the manufacturer string
      → used by: M3 mapper to find wholesalers

The ChromaDB collection is loaded ONCE when this module is first
imported, and reused for every search. This is important — loading
the embedding model takes ~3 seconds, so we do it once only.

IMPORTANT: Run from the project root (pharma-retailer-ai/) so that
relative paths to data/chroma_db/ work correctly.
"""

import os
import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv
from modules.m1_knowledge_base.models import MedicineResult

load_dotenv()

# ── paths (relative to project root) ─────────────────────────
CHROMA_DIR  = os.getenv("CHROMA_PATH", "data/chroma_db")
COLLECTION  = "medicines"
MODEL_NAME  = "all-MiniLM-L6-v2"

# ── load ChromaDB once at import time ─────────────────────────
# This block runs exactly once when any module first does:
#   from modules.m1_knowledge_base.search import search_medicine

print("[M1] Loading ChromaDB and embedding model ...")

_embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name=MODEL_NAME
)

_client = chromadb.PersistentClient(path=CHROMA_DIR)

try:
    _collection = _client.get_collection(
        name=COLLECTION,
        embedding_function=_embedding_fn,
    )
    print(f"[M1] Collection '{COLLECTION}' ready — {_collection.count()} medicines loaded.")
except Exception as e:
    raise RuntimeError(
        f"[M1] Could not load ChromaDB collection '{COLLECTION}'.\n"
        f"Make sure you have run: python scripts/ingest_to_chromadb.py\n"
        f"Error: {e}"
    )


# ─────────────────────────────────────────────────────────────
# PUBLIC FUNCTION 1 — used by API, M3, M4, M6
# ─────────────────────────────────────────────────────────────

def search_medicine(query: str, top_k: int = 5) -> list[MedicineResult]:
    """
    Search the medicine knowledge base using semantic similarity.

    Args:
        query : any text — brand name, salt name, partial name, use case
                e.g. "paracetamol", "dolo", "fever tablet", "Micro Labs"
        top_k : number of results to return (default 5)

    Returns:
        List of MedicineResult objects sorted by similarity (best first)

    Examples:
        results = search_medicine("paracetamol fever")
        results = search_medicine("azithromycin 500mg")
        results = search_medicine("Micro Labs antibiotic")
        results = search_medicine("diabetes blood sugar")

    Called by:
        - api/routers/medicines.py      → /api/medicines/search endpoint
        - modules/m3_wholesaler/mapper.py → get manufacturer for a medicine
        - modules/m4_agent/nodes.py      → verify medicine before ordering
        - modules/m6_prescription/checker.py → validate prescription names
    """
    if not query or not query.strip():
        return []

    results = _collection.query(
        query_texts=[query.strip()],
        n_results=min(top_k, _collection.count()),
    )

    medicines = []
    ids        = results["ids"][0]
    metadatas  = results["metadatas"][0]
    distances  = results["distances"][0]

    for med_id, meta, dist in zip(ids, metadatas, distances):
        # ChromaDB returns cosine distance (0 = identical, 2 = opposite)
        # Convert to a 0-100 similarity score that's easy to read
        similarity = round((1 - dist) * 100, 1)

        medicines.append(MedicineResult(
            medicine_id      = med_id,
            brand_name       = meta.get("brand_name", ""),
            salt_composition = meta.get("salt_composition", ""),
            manufacturer     = meta.get("manufacturer", ""),
            category         = meta.get("category", ""),
            schedule_type    = meta.get("schedule_type", ""),
            uses             = meta.get("uses", ""),
            similarity_score = similarity,
        ))

    return medicines


# ─────────────────────────────────────────────────────────────
# PUBLIC FUNCTION 2 — used by M3 mapper only
# ─────────────────────────────────────────────────────────────

def get_manufacturer_for_medicine(medicine_name: str) -> str | None:
    """
    Given a medicine name, return the manufacturer of the best match.

    This is a convenience wrapper around search_medicine() used by M3
    when it needs to look up which wholesalers stock a given medicine.

    Args:
        medicine_name : brand name or salt name of the medicine

    Returns:
        Manufacturer string (e.g. "Micro Labs Ltd") or None if not found

    Example:
        mfr = get_manufacturer_for_medicine("Dolo 650")
        # returns "Micro Labs Ltd"

        mfr = get_manufacturer_for_medicine("azithromycin")
        # returns "Alembic Pharmaceuticals Ltd"

    Called by:
        - modules/m3_wholesaler/mapper.py
    """
    results = search_medicine(medicine_name, top_k=1)
    if not results:
        return None

    top = results[0]

    # Only return if the match is reasonably confident (>25% similarity)
    # Below 25% usually means the medicine name was not found at all
    if top.similarity_score < 25.0:
        return None

    return top.manufacturer


# ─────────────────────────────────────────────────────────────
# PUBLIC FUNCTION 3 — used by M6 prescription checker
# ─────────────────────────────────────────────────────────────

def validate_medicine_name(medicine_name: str) -> MedicineResult | None:
    """
    Given a medicine name (possibly from OCR / messy prescription text),
    find the best matching medicine in the database.

    Returns the top match if similarity > 30%, else None.
    M6 uses this to clean up medicine names extracted from prescriptions.

    Args:
        medicine_name : raw medicine name from OCR or Gemini extraction

    Returns:
        Best matching MedicineResult, or None if no good match found

    Called by:
        - modules/m6_prescription/checker.py
    """
    results = search_medicine(medicine_name, top_k=1)
    if not results:
        return None

    top = results[0]
    if top.similarity_score < 30.0:
        return None

    return top


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST — run this file directly to verify
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    test_queries = [
        "paracetamol fever",
        "azithromycin 500",
        "blood pressure tablet",
        "Micro Labs",
        "diabetes sugar",
    ]

    print("\n── M1 Search Test ─────────────────────────────────────")
    for q in test_queries:
        print(f"\nQuery: '{q}'")
        results = search_medicine(q, top_k=3)
        for r in results:
            print(f"  [{r.similarity_score:5.1f}%] {r.brand_name}")
            print(f"           Salt: {r.salt_composition}")
            print(f"           Mfr : {r.manufacturer}")

    print("\n── Manufacturer lookup test ───────────────────────────")
    for name in ["Dolo", "Azithral 500", "Omez"]:
        mfr = get_manufacturer_for_medicine(name)
        print(f"  '{name}' → {mfr}")
