"""
ingest_to_chromadb.py
=====================
Run this ONCE after clean_data.py has finished.

What it does:
  1. Reads data/processed/medicines_chromadb.csv
  2. Embeds each medicine's search_text using HuggingFace all-MiniLM-L6-v2
     (downloads ~90 MB on first run, then cached locally)
  3. Stores all embeddings + metadata in ChromaDB at data/chroma_db/
  4. ChromaDB persists to disk — you never need to run this again
     unless you want to add more medicines

Usage:
  cd pharma-retailer-ai
  pip install chromadb sentence-transformers pandas
  python scripts/ingest_to_chromadb.py

Time estimate:
  ~3-8 minutes for 11,000 medicines on CPU (one-time cost)
"""

import pandas as pd
import chromadb
from chromadb.utils import embedding_functions
import os
import time

CHROMA_CSV  = "data/processed/medicines_chromadb.csv"
CHROMA_DIR  = "data/chroma_db"
COLLECTION  = "medicines"
BATCH_SIZE  = 200   # ChromaDB handles batches efficiently; 200 is safe


def main():
    # ── verify input ──
    if not os.path.exists(CHROMA_CSV):
        print(f"ERROR: {CHROMA_CSV} not found.")
        print("Run python scripts/clean_data.py first.")
        return

    print(f"Reading {CHROMA_CSV} ...")
    df = pd.read_csv(CHROMA_CSV)
    print(f"  {len(df)} medicines to ingest")

    # ── set up embedding function ──
    # Uses HuggingFace all-MiniLM-L6-v2 — free, runs on CPU
    # First run downloads ~90 MB model to ~/.cache/huggingface/
    print("\nLoading embedding model (downloads ~90MB on first run) ...")
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
    print("  Model ready.")

    # ── set up ChromaDB ──
    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)

    # Delete existing collection if re-running (clean slate)
    existing = [c.name for c in client.list_collections()]
    if COLLECTION in existing:
        print(f"\nExisting '{COLLECTION}' collection found — deleting for fresh ingest ...")
        client.delete_collection(COLLECTION)

    collection = client.create_collection(
        name=COLLECTION,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"}   # cosine similarity for text
    )
    print(f"Created collection '{COLLECTION}'")

    # ── ingest in batches ──
    total   = len(df)
    batches = (total + BATCH_SIZE - 1) // BATCH_SIZE
    print(f"\nIngesting {total} medicines in {batches} batches of {BATCH_SIZE} ...")
    start = time.time()

    for i in range(batches):
        batch_df = df.iloc[i * BATCH_SIZE : (i + 1) * BATCH_SIZE]

        ids        = batch_df["medicine_id"].tolist()
        documents  = batch_df["search_text"].tolist()
        metadatas  = batch_df[[
            "brand_name",
            "salt_composition",
            "manufacturer",
            "category",
            "schedule_type",
            "uses",
        ]].to_dict(orient="records")

        # Clean metadata — ChromaDB requires all values to be str/int/float/bool
        clean_meta = []
        for m in metadatas:
            clean_meta.append({k: (str(v) if v else "") for k, v in m.items()})

        collection.add(
            ids=ids,
            documents=documents,
            metadatas=clean_meta,
        )

        elapsed = time.time() - start
        pct     = ((i + 1) / batches) * 100
        print(f"  Batch {i+1:3d}/{batches} done  ({pct:5.1f}%)  [{elapsed:.0f}s elapsed]")

    total_time = time.time() - start
    print(f"\nIngestion complete in {total_time:.1f}s")
    print(f"Collection '{COLLECTION}' has {collection.count()} items")
    print(f"Persisted at: {CHROMA_DIR}/")
    print("\nNow run: python scripts/verify_chromadb.py")


if __name__ == "__main__":
    main()
