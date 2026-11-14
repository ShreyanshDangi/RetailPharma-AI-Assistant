"""
database/reset_demo_db.py
=========================
Resets the dynamic database for clean, safe demo presentations:
  1. Leaves ChromaDB (11,498 medicine catalog) 100% UNTOUCHED.
  2. Creates a clean inventory.db directly from schema.sql.
  3. Seeds 5 completely FICTIONAL wholesalers (with dummy addresses and phone numbers).
  4. Seeds a clean, initial shop inventory of 5 common medicines with future 2027 expiry dates.
  5. Clears old test PDFs in data/orders/ and uploaded images in data/prescriptions/.
"""

import sqlite3
import os
import sys
import glob

sys.path.insert(0, ".")
from database.init_db import init_db

DB_PATH = "database/inventory.db"

# ── 100% Fictional Wholesalers (No real names, areas, or numbers) ──
FICTIONAL_WHOLESALERS = [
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

# ── Clean Initial Shop Inventory (with 2027 Expiry Dates) ──
INITIAL_INVENTORY = [
    {
        "medicine_name":    "Dolo 650 Tablet",
        "salt_composition": "Paracetamol (650mg)",
        "manufacturer":     "Micro Labs Ltd",
        "quantity":         50,
        "expiry_date":      "2027-12-31",
        "purchase_price":   22.0,
        "selling_price":    28.0,
    },
    {
        "medicine_name":    "Crocin Advance Tablet",
        "salt_composition": "Paracetamol (500mg)",
        "manufacturer":     "GlaxoSmithKline Consumer Healthcare",
        "quantity":         35,
        "expiry_date":      "2027-09-30",
        "purchase_price":   18.0,
        "selling_price":    22.0,
    },
    {
        "medicine_name":    "Cetirizine 10mg Tablet",
        "salt_composition": "Cetirizine (10mg)",
        "manufacturer":     "Cipla Ltd",
        "quantity":         40,
        "expiry_date":      "2027-06-30",
        "purchase_price":   12.0,
        "selling_price":    18.0,
    },
    {
        "medicine_name":    "Pan 40 Tablet",
        "salt_composition": "Pantoprazole (40mg)",
        "manufacturer":     "Alkem Laboratories Ltd",
        "quantity":         25,
        "expiry_date":      "2027-10-31",
        "purchase_price":   65.0,
        "selling_price":    85.0,
    },
    {
        "medicine_name":    "Augmentin 625 Duo Tablet",
        "salt_composition": "Amoxycillin (500mg) + Clavulanic Acid (125mg)",
        "manufacturer":     "GlaxoSmithKline Pharmaceuticals Ltd",
        "quantity":         20,
        "expiry_date":      "2027-11-30",
        "purchase_price":   140.0,
        "selling_price":    175.0,
    },
]


def reset():
    print("=" * 60)
    print(" PharmAI — Demo Database Sanitization & Reset")
    print("=" * 60)

    # 1. Fresh database creation from schema.sql
    print("\n1. Initializing clean database from schema.sql...")
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except Exception:
            pass

    init_db()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # 2. Seed Fictional Wholesalers
    print("\n2. Seeding 5 fictional wholesalers (100% dummy data)...")
    for w in FICTIONAL_WHOLESALERS:
        cur.execute(
            """
            INSERT INTO wholesalers (name, address, whatsapp_number, email, is_active)
            VALUES (?, ?, ?, ?, 1)
            """,
            (w["name"], w["address"], w["whatsapp_number"], w["email"]),
        )
        wid = cur.lastrowid
        for company in w["companies"]:
            cur.execute(
                "INSERT INTO wholesaler_companies (wholesaler_id, company_name) VALUES (?, ?)",
                (wid, company),
            )
        print(f"   ✓ Added wholesaler: {w['name']}")
    conn.commit()

    # 3. Seed Initial Shop Inventory
    print("\n3. Seeding clean initial shop inventory...")
    for item in INITIAL_INVENTORY:
        cur.execute(
            """
            INSERT INTO inventory
                (medicine_name, salt_composition, manufacturer, quantity, expiry_date, purchase_price, selling_price)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["medicine_name"],
                item["salt_composition"],
                item["manufacturer"],
                item["quantity"],
                item["expiry_date"],
                item["purchase_price"],
                item["selling_price"],
            ),
        )
        print(f"   ✓ In Stock: {item['medicine_name']} ({item['quantity']} units)")
    conn.commit()
    conn.close()

    # 4. Clean old generated files (leave folders intact)
    print("\n4. Cleaning old generated files...")
    for f in glob.glob("data/orders/*.pdf"):
        try:
            os.remove(f)
        except Exception:
            pass
    for f in glob.glob("data/prescriptions/*.*"):
        try:
            os.remove(f)
        except Exception:
            pass
    print("   ✓ Cleared old PDFs and prescription scans.")

    print("\n" + "=" * 60)
    print(" RESET COMPLETE!")
    print(" - ChromaDB (11,498 medicine catalog): UNTOUCHED")
    print(f" - Shop Inventory: {len(INITIAL_INVENTORY)} initial medicines (unexpired 2027)")
    print(f" - Wholesalers: {len(FICTIONAL_WHOLESALERS)} fictional suppliers")
    print(" - Order history & logs: Completely clean (0 old records)")
    print("=" * 60)


if __name__ == "__main__":
    reset()
