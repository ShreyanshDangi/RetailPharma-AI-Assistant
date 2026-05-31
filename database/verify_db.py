"""
verify_db.py
============
Run after init_db.py and seed_wholesalers.py to confirm
the database is set up correctly.

Usage:
    cd pharma-retailer-ai
    python database/verify_db.py
"""

import sqlite3
import os

DB_PATH = "database/inventory.db"


def verify():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: {DB_PATH} not found. Run python database/init_db.py first.")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print(f"Database: {DB_PATH}\n")

    # ── table list and row counts ──
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    tables = [row["name"] for row in cur.fetchall()]

    print(f"{'Table':<30} {'Rows':>6}")
    print("─" * 38)
    for t in tables:
        cur.execute(f"SELECT COUNT(*) as cnt FROM {t};")
        cnt = cur.fetchone()["cnt"]
        print(f"  {t:<28} {cnt:>6}")

    # ── wholesaler details ──
    print("\n── Wholesalers ───────────────────────────────────────────")
    cur.execute("SELECT * FROM wholesalers ORDER BY id;")
    wholesalers = cur.fetchall()

    for w in wholesalers:
        print(f"\n  [{w['id']}] {w['name']}")
        print(f"       Address : {w['address']}")
        print(f"       WhatsApp: {w['whatsapp_number']}")

        cur.execute(
            "SELECT company_name FROM wholesaler_companies WHERE wholesaler_id = ? ORDER BY company_name;",
            (w["id"],),
        )
        companies = [r["company_name"] for r in cur.fetchall()]
        print(f"       Companies ({len(companies)}):")
        for c in companies:
            print(f"         • {c}")

    # ── inventory (will be empty until you add stock) ──
    print("\n── Inventory ─────────────────────────────────────────────")
    cur.execute("SELECT COUNT(*) as cnt FROM inventory;")
    inv_count = cur.fetchone()["cnt"]
    if inv_count == 0:
        print("  (empty — add medicines via the API or seed_inventory.py)")
    else:
        cur.execute("SELECT * FROM inventory LIMIT 5;")
        rows = cur.fetchall()
        for r in rows:
            print(f"  {r['medicine_name']:<30} qty:{r['quantity']}  exp:{r['expiry_date']}")

    conn.close()
    print("\n── Verification complete ─────────────────────────────────")
    print("Database is ready for modules M2 through M8.")


if __name__ == "__main__":
    verify()
