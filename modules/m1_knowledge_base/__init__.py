"""
modules/m1_knowledge_base/__init__.py
======================================
Makes m1_knowledge_base a Python package.

Other modules import from here like:
    from modules.m1_knowledge_base import search_medicine
    from modules.m1_knowledge_base import get_manufacturer_for_medicine
    from modules.m1_knowledge_base import validate_medicine_name
"""

# Intentionally NOT importing search here.
# search.py loads ChromaDB + HuggingFace model at import time (~3s).
# Import it explicitly only where needed:
#
#   from modules.m1_knowledge_base.search import search_medicine
#   from modules.m1_knowledge_base.search import get_manufacturer_for_medicine
#   from modules.m1_knowledge_base.search import validate_medicine_name
#
# Models (Pydantic schemas) are safe to import anywhere:
#   from modules.m1_knowledge_base.models import MedicineResult

__all__ = ["search_medicine", "get_manufacturer_for_medicine", "validate_medicine_name"]
