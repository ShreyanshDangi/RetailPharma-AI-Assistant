"""
seed_wholesalers.py
===================
Inserts dummy wholesaler data into the database for testing.

YOU control this data. Add your local wholesalers here.
Each wholesaler has:
  - name, address, whatsapp_number
  - a list of companies they stock (must match manufacturer names in ChromaDB)

Usage:
    cd pharma-retailer-ai
    python database/seed_wholesalers.py

Run AFTER init_db.py.
Safe to re-run — it clears existing data and reseeds fresh.

HOW TO ADD YOUR OWN WHOLESALERS:
  1. Find the manufacturer names from data/processed/manufacturer_list.txt
  2. Add a new dict to the WHOLESALERS list below
  3. In companies list, use EXACT manufacturer names from the txt file
  4. Re-run this script
"""

import sqlite3
import os

DB_PATH = "database/inventory.db"

# ─────────────────────────────────────────────────────────────────────────────
# EDIT THIS LIST to add your real/dummy wholesalers
# company_name values MUST match manufacturer names from manufacturer_list.txt
# ─────────────────────────────────────────────────────────────────────────────

WHOLESALERS = [
    {
        "name":            "Sharma Medical Wholesale",
        "address":         "12, Nehru Market, Jaipur, Rajasthan 302001",
        "whatsapp_number": "+919876543210",
        "email":           "sharma.medical@example.com",
        "companies": [
            "Micro Labs Ltd",
            "Cipla Ltd",
            "Sun Pharmaceutical Industries Ltd",
            "Mankind Pharma Ltd",
            "Alkem Laboratories Ltd",
        ],
    },
    {
        "name":            "Rajasthan Pharma Distributors",
        "address":         "45, MI Road, Jaipur, Rajasthan 302001",
        "whatsapp_number": "+919876543211",
        "email":           "rajpharma@example.com",
        "companies": [
            "Dr Reddy's Laboratories Ltd",
            "Zydus Cadila",
            "Lupin Ltd",
            "Abbott",
            "Alembic Pharmaceuticals Ltd",
        ],
    },
    {
        "name":            "City Medical Suppliers",
        "address":         "78, Tonk Road, Jaipur, Rajasthan 302015",
        "whatsapp_number": "+919876543212",
        "email":           "citymedical@example.com",
        "companies": [
            "GlaxoSmithKline Pharmaceuticals Ltd",
            "Sanofi India Ltd",
            "Pfizer Ltd",
            "Novartis India Ltd",
            "Torrent Pharmaceuticals Ltd",
        ],
    },
    {
        "name":            "Pooja Drug House",
        "address":         "23, Vaishali Nagar, Jaipur, Rajasthan 302021",
        "whatsapp_number": "+919876543213",
        "email":           "poojadrugs@example.com",
        "companies": [
            "Intas Pharmaceuticals Ltd",
            "Macleods Pharmaceuticals Pvt Ltd",
            "FDC Limited",
            "USV Ltd",
            "Cadila Healthcare Ltd",
        ],
    },
    {
        "name":            "Ganesh Pharma Agencies",
        "address":         "56, Sanganer Road, Jaipur, Rajasthan 302029",
        "whatsapp_number": "+919876543214",
        "email":           "ganeshpharma@example.com",
        "companies": [
            "Ranbaxy Laboratories Ltd",
            "Elder Pharmaceuticals Ltd",
            "Morepen Laboratories Ltd",
            "Bal Pharma Ltd",
            "Strassenburg Pharmaceuticals.Ltd",
        ],
    },
]

# ─────────────────────────────────────────────────────────────────────────────


def seed():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: {DB_PATH} not found. Run python database/init_db.py first.")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # ── clear existing data (clean reseed) ──
    cur.execute("DELETE FROM wholesaler_companies;")
    cur.execute("DELETE FROM wholesalers;")
    conn.commit()
    print("Cleared existing wholesaler data.")

    # ── insert each wholesaler ──
    for w in WHOLESALERS:
        cur.execute(
            """
            INSERT INTO wholesalers (name, address, whatsapp_number, email, is_active)
            VALUES (?, ?, ?, ?, 1)
            """,
            (w["name"], w["address"], w["whatsapp_number"], w["email"]),
        )
        wholesaler_id = cur.lastrowid

        for company in w["companies"]:
            cur.execute(
                "INSERT INTO wholesaler_companies (wholesaler_id, company_name) VALUES (?, ?)",
                (wholesaler_id, company),
            )

        print(f"  ✓ Added: {w['name']}  ({len(w['companies'])} companies)")

    conn.commit()
    conn.close()

    # ── summary ──
    print(f"\nSeeded {len(WHOLESALERS)} wholesalers.")
    print("\nTo verify, run:")
    print("  python database/verify_db.py")


if __name__ == "__main__":
    seed()
