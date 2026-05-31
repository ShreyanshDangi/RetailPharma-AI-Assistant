"""
verify_chromadb.py
==================
Run after ingest_to_chromadb.py to confirm everything is working.

Tests 10 realistic search queries and prints the top 3 results for each.
If results look sensible, your M1 knowledge base is ready.

Usage:
  cd pharma-retailer-ai
  python scripts/verify_chromadb.py
"""

import chromadb
from chromadb.utils import embedding_functions

CHROMA_DIR = "data/chroma_db"
COLLECTION = "medicines"

TEST_QUERIES = [
    "paracetamol fever",
    "dolo 650",
    "amoxicillin antibiotic",
    "blood pressure amlodipine",
    "diabetes metformin",
    "omeprazole acidity",
    "cetirizine allergy",
    "Micro Labs",
    "azithromycin 500",
    "vitamin d3 deficiency",
]


def main():
    print("Connecting to ChromaDB ...")
    client = chromadb.PersistentClient(path=CHROMA_DIR)

    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    try:
        collection = client.get_collection(name=COLLECTION, embedding_function=ef)
    except Exception:
        print("ERROR: Collection not found. Run ingest_to_chromadb.py first.")
        return

    print(f"Collection '{COLLECTION}' found with {collection.count()} items\n")
    print("=" * 65)

    for query in TEST_QUERIES:
        results = collection.query(
            query_texts=[query],
            n_results=3,
        )

        print(f"\nQuery: \"{query}\"")
        print("-" * 65)

        ids       = results["ids"][0]
        metas     = results["metadatas"][0]
        distances = results["distances"][0]

        for rank, (mid, meta, dist) in enumerate(zip(ids, metas, distances), 1):
            score = round((1 - dist) * 100, 1)   # cosine → similarity %
            print(f"  {rank}. [{score:5.1f}%] {meta['brand_name']}")
            print(f"        Salt : {meta['salt_composition'][:70]}")
            print(f"        Mfr  : {meta['manufacturer']}")
            print(f"        Cat  : {meta['category']}  |  Schedule: {meta['schedule_type']}")

    print("\n" + "=" * 65)
    print("Verification complete.")
    print("If results above look sensible, ChromaDB is ready for Module 1 (M1).")


if __name__ == "__main__":
    main()
