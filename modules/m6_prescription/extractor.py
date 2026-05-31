"""
modules/m6_prescription/extractor.py
=======================================
Uses Gemini Flash to extract structured medicine data
from raw OCR text of a prescription.

OCR gives messy text like:
  "Tab Azihrtal 500 mg 1-0-1 5 days
   Cap Omez 20 mgg BD x 7 dys
   Dolo 65O TDS"

Gemini converts this into clean structured JSON:
  [
    {"medicine_name": "Azithral 500mg", "dosage": "500mg", ...},
    {"medicine_name": "Omez 20mg",      "dosage": "20mg",  ...},
    {"medicine_name": "Dolo 650",       "dosage": "650mg", ...}
  ]

Also has a rule-based fallback that works without Gemini API.

Called by:
  modules/m6_prescription/checker.py → process_prescription()
"""

import os
import re
import json
from dotenv import load_dotenv
from modules.m6_prescription.models import ExtractedMedicine

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
_model = None

if GEMINI_API_KEY:
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        _model = genai.GenerativeModel("gemini-1.5-flash")
    except ImportError:
        print("[M6 Extractor] google-generativeai not installed -- using fallback parser")

# ── Gemini system prompt ──────────────────────────────────────
EXTRACTION_PROMPT = """You are a pharmacist assistant helping read handwritten and printed prescriptions.

Here is the raw text extracted from a prescription using OCR:

---
{ocr_text}
---

Extract all medicine names from this prescription. The text may contain:
- Abbreviations: Tab (tablet), Cap (capsule), Inj (injection), Syr (syrup)
- Frequency codes: OD (once daily), BD (twice daily), TDS (three times daily), QID (four times daily)
- Dosage patterns: 1-0-1 means morning-afternoon-night
- Typos from OCR: "Azihrtal" means "Azithral", "mgg" means "mg"
- Hindi/Hinglish medicine names mixed with English

For each medicine found, extract:
1. medicine_name: Clean brand name (fix obvious OCR typos, remove "Tab/"Cap" prefix)
2. dosage: Strength like "500mg", "20mg", "650mg"
3. frequency: How often — "once daily", "twice daily", "three times daily", or original code
4. duration: How many days — "5 days", "1 week", or "" if not mentioned

Return ONLY a JSON array. No explanation. No markdown. Example format:
[
  {{"medicine_name": "Azithral 500", "dosage": "500mg", "frequency": "once daily", "duration": "5 days"}},
  {{"medicine_name": "Omez 20", "dosage": "20mg", "frequency": "twice daily", "duration": "7 days"}}
]

If the text is completely unreadable or has no medicines, return: []
"""


def extract_medicines_from_text(ocr_text: str) -> list[ExtractedMedicine]:
    """
    Extract structured medicine data from raw OCR prescription text.

    Uses Gemini Flash if API key is available.
    Falls back to rule-based extraction if not.

    Args:
        ocr_text: Raw text from Tesseract OCR

    Returns:
        List of ExtractedMedicine objects

    Called by:
        checker.py → process_prescription()

    Example:
        medicines = extract_medicines_from_text(
            "Tab Azithral 500mg OD x 5 days\\nCap Omez 20 BD 7 days"
        )
        # [ExtractedMedicine(medicine_name="Azithral 500mg", dosage="500mg", ...),
        #  ExtractedMedicine(medicine_name="Omez 20", dosage="20mg", ...)]
    """
    if not ocr_text or not ocr_text.strip():
        return []

    if _model and GEMINI_API_KEY:
        return _gemini_extract(ocr_text)
    else:
        print("[M6 Extractor] No GEMINI_API_KEY — using rule-based fallback extractor")
        return _fallback_extract(ocr_text)


def _gemini_extract(ocr_text: str) -> list[ExtractedMedicine]:
    """Use Gemini to extract medicines from OCR text."""
    try:
        prompt   = EXTRACTION_PROMPT.format(ocr_text=ocr_text)
        response = _model.generate_content(prompt)
        text     = response.text.strip()

        # Strip markdown fences if present
        text = re.sub(r"```json\s*", "", text)
        text = re.sub(r"```\s*",     "", text)
        text = text.strip()

        data = json.loads(text)

        if not isinstance(data, list):
            print(f"[M6 Extractor] Gemini returned non-list: {type(data)} — using fallback")
            return _fallback_extract(ocr_text)

        medicines = []
        for item in data:
            if not isinstance(item, dict):
                continue
            name = item.get("medicine_name", "").strip()
            if not name:
                continue
            medicines.append(ExtractedMedicine(
                medicine_name = name,
                dosage        = str(item.get("dosage", "")).strip(),
                frequency     = str(item.get("frequency", "")).strip(),
                duration      = str(item.get("duration", "")).strip(),
            ))

        print(f"[M6 Extractor] Gemini extracted {len(medicines)} medicines")
        return medicines

    except json.JSONDecodeError:
        print(f"[M6 Extractor] Gemini JSON parse error — using fallback")
        return _fallback_extract(ocr_text)
    except Exception as e:
        print(f"[M6 Extractor] Gemini error: {e} — using fallback")
        return _fallback_extract(ocr_text)


def _fallback_extract(ocr_text: str) -> list[ExtractedMedicine]:
    """
    Rule-based medicine extraction without Gemini.
    Handles most standard prescription formats.
    Used when GEMINI_API_KEY is not set or Gemini fails.
    """
    medicines  = []
    seen_names = set()

    # ── Common prescription prefixes to strip ─────────────────
    prefixes = r"^(?:tab\.?|cap\.?|syr\.?|inj\.?|drops?\.?|oint\.?|gel\.?|cream\.?)\s*"

    # ── Frequency mapping ──────────────────────────────────────
    freq_map = {
        r"\bod\b":    "once daily",
        r"\bbd\b":    "twice daily",
        r"\btds\b":   "three times daily",
        r"\bqid\b":   "four times daily",
        r"\b1-0-1\b": "twice daily",
        r"\b1-1-1\b": "three times daily",
        r"\b1-0-0\b": "once daily (morning)",
        r"\b0-0-1\b": "once daily (night)",
        r"\bonce\s+daily\b":  "once daily",
        r"\btwice\s+daily\b": "twice daily",
    }

    lines = ocr_text.split("\n")

    for line in lines:
        line = line.strip()
        if len(line) < 4:
            continue

        # Strip common prefixes
        clean = re.sub(prefixes, "", line, flags=re.IGNORECASE).strip()

        # Must start with a letter (medicine names do)
        if not clean or not clean[0].isalpha():
            continue

        # Skip lines that are clearly not medicine names
        skip_patterns = [
            r"^(?:rx|prescription|date|patient|doctor|dr\.?|hospital|clinic|age|sex|name)",
            r"^(?:diagnosis|advice|follow|next|visit|tel|ph:|mob|address)",
            r"^\d+[\.\)]\s*$",  # just numbers
        ]
        if any(re.match(p, clean, re.IGNORECASE) for p in skip_patterns):
            continue

        # Extract medicine name (first 1-3 words before dosage/frequency)
        name_match = re.match(
            r"([A-Za-z][A-Za-z0-9\-\+\s]{2,40?})(?:\s+\d+\s*mg|\s+\d+\s*ml|\s+\d+\s*mcg|$)",
            clean
        )
        if not name_match:
            # Simpler: take first 3 words
            words = clean.split()
            name  = " ".join(words[:min(3, len(words))])
        else:
            name = name_match.group(1).strip()

        # Remove trailing single characters or numbers
        name = re.sub(r"\s+\d+\s*$", "", name).strip()

        if len(name) < 3 or name.lower() in seen_names:
            continue
        seen_names.add(name.lower())

        # Extract dosage
        dosage_match = re.search(r"(\d+(?:\.\d+)?)\s*(mg|ml|mcg|iu|g)\b", clean, re.IGNORECASE)
        dosage = f"{dosage_match.group(1)}{dosage_match.group(2)}" if dosage_match else ""

        # Extract frequency
        frequency = ""
        for pattern, freq_text in freq_map.items():
            if re.search(pattern, clean, re.IGNORECASE):
                frequency = freq_text
                break

        # Extract duration
        dur_match = re.search(
            r"(?:for\s+)?(\d+)\s*(?:days?|weeks?|months?)",
            clean, re.IGNORECASE
        )
        duration = dur_match.group(0).strip() if dur_match else ""

        medicines.append(ExtractedMedicine(
            medicine_name = name,
            dosage        = dosage,
            frequency     = frequency,
            duration      = duration,
        ))

    print(f"[M6 Extractor] Fallback extracted {len(medicines)} medicines")
    return medicines


# ─────────────────────────────────────────────────────────────
# QUICK MANUAL TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")

    sample_texts = [
        # Typical printed prescription
        """
        Tab Azithral 500mg OD x 5 days
        Cap Omez 20mg BD x 7 days
        Tab Dolo 650 TDS x 3 days
        Syr Benadryl 10ml BD x 5 days
        """,
        # Handwritten OCR style
        """
        Rx
        1. Azihrtal 5OO mg 1-0-0 5 days
        2. Omez 2O cap BD 1 wk
        3. Crocin 65O tds
        4. Cetrizine 10 od hs
        """,
        # Mixed Hindi/English
        """
        Dolo 650 - TDS - 3 din
        Azithral 500 - OD - 5 days
        Pan 40 - BD - 7 days
        """,
    ]

    print("── M6 Extractor Test ──────────────────────────────────")
    if _model:
        print("Using: Gemini Flash")
    else:
        print("Using: Rule-based fallback (set GEMINI_API_KEY for better results)")

    for i, text in enumerate(sample_texts, 1):
        print(f"\n── Sample {i} ────────────────────────────────────────")
        print(f"Input text:\n{text.strip()}")
        print("\nExtracted medicines:")
        medicines = extract_medicines_from_text(text)
        if not medicines:
            print("  (none extracted)")
        for m in medicines:
            print(f"  ✓ {m.medicine_name}")
            if m.dosage:     print(f"    Dosage   : {m.dosage}")
            if m.frequency:  print(f"    Frequency: {m.frequency}")
            if m.duration:   print(f"    Duration : {m.duration}")
