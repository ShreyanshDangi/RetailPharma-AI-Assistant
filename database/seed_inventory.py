"""
seed_inventory.py
=================
OPTIONAL — adds sample medicines to your shop's inventory for testing.

In real use, you add inventory through the M7 dashboard UI or the API.
This script is only for quickly testing M2, M4, M6 during development.

Usage:
    cd pharma-retailer-ai
    python database/seed_inventory.py

Edit the INVENTORY list below to match medicines you actually stock.
Dates are in YYYY-MM-DD format.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = "database/inventory.db"

# ── Edit this list to reflect your actual stock ──────────────
INVENTORY = [
    {
        "medicine_name":   "Dolo 650 Tablet",
        "salt_composition": "Paracetamol (650mg)",
        "manufacturer":    "Micro Labs Ltd",
        "quantity":        50,
        "expiry_date":     "2026-12-31",
        "purchase_price":  22.0,
        "selling_price":   28.0,
    },
    {
        "medicine_name":   "Crocin Advance Tablet",
        "salt_composition": "Paracetamol (500mg)",
        "manufacturer":    "GlaxoSmithKline Consumer Healthcare",
        "quantity":        30,
        "expiry_date":     "2026-09-30",
        "purchase_price":  18.0,
        "selling_price":   22.0,
    },
    {
        "medicine_name":   "Omez 20 Capsule",
        "salt_composition": "Omeprazole (20mg)",
        "manufacturer":    "Dr Reddy's Laboratories Ltd",
        "quantity":        40,
        "expiry_date":     "2025-08-31",   # ← intentionally near-expiry for alert testing
        "purchase_price":  55.0,
        "selling_price":   70.0,
    },
    {
        "medicine_name":   "Cetirizine 10mg Tablet",
        "salt_composition": "Cetirizine (10mg)",
        "manufacturer":    "Cipla Ltd",
        "quantity":        60,
        "expiry_date":     "2027-03-31",
        "purchase_price":  12.0,
        "selling_price":   18.0,
    },
    {
        "medicine_name":   "Metformin 500 Tablet",
        "salt_composition": "Metformin Hydrochloride (500mg)",
        "manufacturer":    "Sun Pharmaceutical Industries Ltd",
        "quantity":        100,
        "expiry_date":     "2026-11-30",
        "purchase_price":  35.0,
        "selling_price":   45.0,
    },
    {
        "medicine_name":   "Pan 40 Tablet",
        "salt_composition": "Pantoprazole (40mg)",
        "manufacturer":    "Alkem Laboratories Ltd",
        "quantity":        5,              # ← low stock for alert testing
        "expiry_date":     "2026-10-31",
        "purchase_price":  60.0,
        "selling_price":   80.0,
    },
    {
        "medicine_name":   "Allegra 120 Tablet",
        "salt_composition": "Fexofenadine (120mg)",
        "manufacturer":    "Sanofi India Ltd",
        "quantity":        25,
        "expiry_date":     "2025-07-31",   # ← expiring soon for alert testing
        "purchase_price":  90.0,
        "selling_price":   115.0,
    },
]
# ─────────────────────────────────────────────────────────────


def seed():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: {DB_PATH} not found. Run python database/init_db.py first.")
        return

    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    now  = datetime.now().isoformat(sep=" ", timespec="seconds")

    inserted = 0
    for item in INVENTORY:
        # Check if already exists (avoid duplicate seeding)
        cur.execute(
            "SELECT id FROM inventory WHERE medicine_name = ?",
            (item["medicine_name"],)
        )
        if cur.fetchone():
            print(f"  ⚠ Already exists, skipping: {item['medicine_name']}")
            continue

        cur.execute(
            """
            INSERT INTO inventory
                (medicine_name, salt_composition, manufacturer, quantity,
                 expiry_date, purchase_price, selling_price, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["medicine_name"],
                item["salt_composition"],
                item["manufacturer"],
                item["quantity"],
                item["expiry_date"],
                item["purchase_price"],
                item["selling_price"],
                now,
                now,
            ),
        )
        inserted += 1
        print(f"  ✓ Added: {item['medicine_name']}  (qty: {item['quantity']})")

    conn.commit()
    conn.close()
    print(f"\nInserted {inserted} medicines into inventory.")
    print("Run python database/verify_db.py to confirm.")


if __name__ == "__main__":
    seed()
