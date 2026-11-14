"""
seed_inventory.py
=================
Adds clean initial sample stock with future 2027 expiry dates for testing/demo.
"""

import sqlite3
import os

DB_PATH = "database/inventory.db"

INVENTORY = [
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


def seed():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: {DB_PATH} not found. Run python database/init_db.py first.")
        return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("DELETE FROM inventory;")
    conn.commit()

    for item in INVENTORY:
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
        print(f"  ✓ Added: {item['medicine_name']} ({item['quantity']} units)")

    conn.commit()
    conn.close()
    print(f"\nSeeded {len(INVENTORY)} initial medicines.")


if __name__ == "__main__":
    seed()
