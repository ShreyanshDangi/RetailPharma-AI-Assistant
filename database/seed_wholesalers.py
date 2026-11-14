"""
seed_wholesalers.py
===================
Inserts 100% fictional wholesaler data into the database for testing and demos.
Zero real names, locations, or phone numbers.
"""

import sqlite3
import os

DB_PATH = "database/inventory.db"

WHOLESALERS = [
    {
        "name":            "Metro Pharma Logistics",
        "address":         "Plot 101, Phase-1 Logistics Hub, Central District 110001",
        "whatsapp_number": "+919999910001",
        "email":           "orders@metropharma.example.com",
        "companies": [
            "Micro Labs Ltd",
            "Cipla Ltd",
            "Sun Pharmaceutical Industries Ltd",
            "Mankind Pharma Ltd",
            "Alkem Laboratories Ltd",
        ],
    },
    {
        "name":            "Apex Healthcare Distributors",
        "address":         "Suite 404, Trade Towers, Sector 12, Metro Zone 110002",
        "whatsapp_number": "+919999910002",
        "email":           "supply@apexhealthcare.example.com",
        "companies": [
            "Dr Reddy's Laboratories Ltd",
            "Zydus Cadila",
            "Lupin Ltd",
            "Abbott",
            "Alembic Pharmaceuticals Ltd",
        ],
    },
    {
        "name":            "Zenith Drug Suppliers",
        "address":         "Unit 15, North Commercial Park, Ring Road 110003",
        "whatsapp_number": "+919999910003",
        "email":           "contact@zenithdrugs.example.com",
        "companies": [
            "GlaxoSmithKline Pharmaceuticals Ltd",
            "Sanofi India Ltd",
            "Pfizer Ltd",
            "Novartis India Ltd",
            "Torrent Pharmaceuticals Ltd",
        ],
    },
    {
        "name":            "PrimeCare Pharma Wholesale",
        "address":         "Building 7B, East Industrial Estate, Metro City 110004",
        "whatsapp_number": "+919999910004",
        "email":           "sales@primecare.example.com",
        "companies": [
            "Intas Pharmaceuticals Ltd",
            "Macleods Pharmaceuticals Pvt Ltd",
            "FDC Limited",
            "USV Ltd",
            "Cadila Healthcare Ltd",
        ],
    },
    {
        "name":            "Universal Medicine Distributors",
        "address":         "Warehouse 22, South Logistics Corridor, Metro Zone 110005",
        "whatsapp_number": "+919999910005",
        "email":           "dispatch@universalmed.example.com",
        "companies": [
            "Ranbaxy Laboratories Ltd",
            "Elder Pharmaceuticals Ltd",
            "Morepen Laboratories Ltd",
            "Bal Pharma Ltd",
            "Strassenburg Pharmaceuticals.Ltd",
        ],
    },
]


def seed():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: {DB_PATH} not found. Run python database/init_db.py first.")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    cur.execute("DELETE FROM wholesaler_companies;")
    cur.execute("DELETE FROM wholesalers;")
    conn.commit()
    print("Cleared existing wholesaler data.")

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
    print(f"\nSeeded {len(WHOLESALERS)} fictional wholesalers.")


if __name__ == "__main__":
    seed()
