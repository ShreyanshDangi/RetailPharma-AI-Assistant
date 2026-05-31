"""
clean_data.py
=============
Run this ONCE after placing your Kaggle CSV at data/raw/medicine_details.csv

What it does:
  1. Reads the raw Kaggle CSV
  2. Cleans and standardises all columns
  3. Infers schedule_type (H / H1 / X / OTC) from medicine name and salt
  4. Infers category from the Uses column
  5. Builds a search_text field (brand + salt + manufacturer) for ChromaDB
  6. Writes three output files to data/processed/

Usage:
  cd pharma-retailer-ai
  python scripts/clean_data.py
"""

import pandas as pd
import re
import os

RAW_PATH      = "data/raw/medicine_details.csv"
CLEAN_PATH    = "data/processed/medicines_clean.csv"
CHROMA_PATH   = "data/processed/medicines_chromadb.csv"
MFR_LIST_PATH = "data/processed/manufacturer_list.txt"

# ── helpers ──────────────────────────────────────────────────────────────────

def clean_text(val):
    """Strip whitespace, fix multiple spaces, handle NaN."""
    if pd.isna(val):
        return ""
    return re.sub(r"\s+", " ", str(val).strip())


def infer_schedule(brand_name: str, salt: str) -> str:
    """
    Very rough schedule inference based on Indian pharma naming conventions.
    H  = prescription-only common medicines
    H1 = habit-forming / controlled (opioids, benzodiazepines, barbiturates)
    X  = highest control (narcotic, psychotropic)
    OTC= over the counter

    This is an approximation. You can manually correct the CSV later.
    """
    combined = (brand_name + " " + salt).lower()

    # Schedule X keywords
    x_keywords = [
        "morphine", "fentanyl", "oxycodone", "tramadol", "buprenorphine",
        "alprazolam", "diazepam", "clonazepam", "lorazepam", "midazolam",
        "zolpidem", "nitrazepam", "codeine", "noscapine combined",
        "phenobarbitone", "barbiturate", "cannabis", "cocaine"
    ]
    if any(k in combined for k in x_keywords):
        return "X"

    # Schedule H1 keywords
    h1_keywords = [
        "cephalosporin", "cefixime", "ceftriaxone", "cefuroxime",
        "meropenem", "imipenem", "vancomycin", "linezolid", "colistin",
        "teicoplanin", "azithromycin", "clarithromycin", "levofloxacin",
        "moxifloxacin", "ciprofloxacin", "ofloxacin",
        "rifampicin", "isoniazid", "ethambutol", "pyrazinamide",
        "fluconazole", "itraconazole", "voriconazole",
        "acyclovir", "oseltamivir"
    ]
    if any(k in combined for k in h1_keywords):
        return "H1"

    # OTC keywords
    otc_keywords = [
        "paracetamol", "aspirin", "ibuprofen", "cetirizine", "loratadine",
        "fexofenadine", "antacid", "ranitidine", "omeprazole",
        "oral rehydration", "ors", "zinc", "vitamin", "calcium",
        "iron", "folic acid", "multivitamin", "glucose", "dextrose",
        "clotrimazole topical", "povidone iodine", "chlorhexidine"
    ]
    if any(k in combined for k in otc_keywords):
        return "OTC"

    # Default: Schedule H (prescription required)
    return "H"


def infer_category(uses: str) -> str:
    """Infer broad therapeutic category from the Uses text."""
    uses_lower = uses.lower()

    mapping = [
        (["diabetes", "blood sugar", "insulin", "glycemic"],          "Antidiabetic"),
        (["blood pressure", "hypertension", "antihypertensive"],      "Antihypertensive"),
        (["antibiotic", "bacterial infection", "infection"],          "Antibiotic"),
        (["pain", "analgesic", "painkiller", "nsaid"],                "Analgesic/NSAID"),
        (["fever", "antipyretic"],                                     "Antipyretic"),
        (["antifungal", "fungal"],                                     "Antifungal"),
        (["antiviral", "virus", "hiv", "hepatitis"],                  "Antiviral"),
        (["cholesterol", "lipid", "statin"],                          "Lipid-lowering"),
        (["heart", "cardiac", "angina", "arrhythmia"],                "Cardiac"),
        (["thyroid"],                                                  "Thyroid"),
        (["vitamin", "supplement", "deficiency", "mineral"],         "Supplement/Vitamin"),
        (["antacid", "acid", "gastric", "stomach", "ulcer", "gerd"], "Gastric"),
        (["cough", "cold", "bronchitis", "expectorant"],             "Respiratory"),
        (["asthma", "bronchodilator", "inhaler"],                    "Antiasthmatic"),
        (["anxiety", "depression", "psychiatric", "antidepressant"], "Psychiatric"),
        (["epilepsy", "seizure", "anticonvulsant"],                  "Anticonvulsant"),
        (["allergy", "antihistamine", "antiallergic"],               "Antiallergic"),
        (["skin", "dermatitis", "eczema", "topical"],                "Dermatological"),
        (["eye", "ophthalmic"],                                       "Ophthalmic"),
        (["malaria", "antimalarial"],                                 "Antimalarial"),
        (["cancer", "oncology", "chemotherapy", "antineoplastic"],   "Oncology"),
        (["anticoagulant", "blood thinner", "clot"],                 "Anticoagulant"),
        (["diuretic", "urine"],                                       "Diuretic"),
        (["muscle relaxant", "spasm"],                                "Muscle Relaxant"),
        (["hormone", "contraceptive", "steroid"],                    "Hormonal"),
    ]

    for keywords, category in mapping:
        if any(k in uses_lower for k in keywords):
            return category

    return "General"


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    # ── verify input ──
    if not os.path.exists(RAW_PATH):
        print(f"ERROR: Raw file not found at {RAW_PATH}")
        print("Please download the Kaggle CSV and save it as data/raw/medicine_details.csv")
        return

    print(f"Reading {RAW_PATH} ...")
    df = pd.read_csv(RAW_PATH)
    print(f"  Rows loaded: {len(df)}")
    print(f"  Columns found: {list(df.columns)}")

    # ── rename columns ──
    df = df.rename(columns={
        "Medicine Name": "brand_name",
        "Composition":   "salt_composition",
        "Uses":          "uses",
        "Side_effects":  "side_effects",
        "Manufacturer":  "manufacturer",
    })

    # ── clean text fields ──
    for col in ["brand_name", "salt_composition", "uses", "side_effects", "manufacturer"]:
        df[col] = df[col].apply(clean_text)

    # ── drop rows with missing brand name or manufacturer ──
    before = len(df)
    df = df[df["brand_name"] != ""]
    df = df[df["manufacturer"] != ""]
    print(f"  Dropped {before - len(df)} rows with empty name/manufacturer")

    # ── drop duplicates on brand_name ──
    before = len(df)
    df = df.drop_duplicates(subset=["brand_name"], keep="first")
    print(f"  Dropped {before - len(df)} duplicate brand names")

    # ── infer schedule_type ──
    print("  Inferring schedule types ...")
    df["schedule_type"] = df.apply(
        lambda row: infer_schedule(row["brand_name"], row["salt_composition"]),
        axis=1
    )

    # ── infer category ──
    print("  Inferring categories ...")
    df["category"] = df["uses"].apply(infer_category)

    # ── build search_text for ChromaDB ──
    # This is the text that gets embedded as a vector.
    # Include brand name, salt, manufacturer, uses so that searching
    # by any of these will surface the right medicine.
    df["search_text"] = (
        df["brand_name"] + " | " +
        df["salt_composition"] + " | " +
        df["manufacturer"] + " | " +
        df["uses"].str[:200]       # first 200 chars of uses only
    )

    # ── generate a unique ID for each medicine ──
    df = df.reset_index(drop=True)
    df["medicine_id"] = df.index.map(lambda i: f"MED{i+1:05d}")

    # ── reorder columns ──
    df = df[[
        "medicine_id",
        "brand_name",
        "salt_composition",
        "manufacturer",
        "category",
        "schedule_type",
        "uses",
        "side_effects",
        "search_text",
    ]]

    # ── write main clean file ──
    os.makedirs("data/processed", exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False, encoding="utf-8")
    print(f"\nWrote {len(df)} rows → {CLEAN_PATH}")

    # ── write ChromaDB-specific file (only what the vector store needs) ──
    chroma_df = df[[
        "medicine_id",
        "brand_name",
        "salt_composition",
        "manufacturer",
        "category",
        "schedule_type",
        "uses",
        "search_text",
    ]]
    chroma_df.to_csv(CHROMA_PATH, index=False, encoding="utf-8")
    print(f"Wrote {len(chroma_df)} rows → {CHROMA_PATH}")

    # ── write unique manufacturer list ──
    manufacturers = sorted(df["manufacturer"].dropna().unique().tolist())
    with open(MFR_LIST_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(manufacturers))
    print(f"Wrote {len(manufacturers)} manufacturers → {MFR_LIST_PATH}")

    # ── summary stats ──
    print("\n── Summary ───────────────────────────────")
    print(f"  Total medicines    : {len(df)}")
    print(f"  Unique manufacturers: {df['manufacturer'].nunique()}")
    print(f"\n  Schedule breakdown:")
    for sched, count in df["schedule_type"].value_counts().items():
        print(f"    {sched:4s} : {count}")
    print(f"\n  Top 10 categories:")
    for cat, count in df["category"].value_counts().head(10).items():
        print(f"    {cat:30s} : {count}")
    print("──────────────────────────────────────────")
    print("\nDone. Now run: python scripts/ingest_to_chromadb.py")


if __name__ == "__main__":
    main()
