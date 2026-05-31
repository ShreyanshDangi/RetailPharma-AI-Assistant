"""
init_db.py
==========
Run this ONCE to create the SQLite database and all tables.

Usage:
    cd pharma-retailer-ai
    python database/init_db.py

What it does:
    1. Creates database/inventory.db (the SQLite file)
    2. Runs schema.sql to create all tables
    3. Confirms each table was created successfully

Run this BEFORE starting any module.
You can safely re-run it — tables are created with IF NOT EXISTS.
"""

import sqlite3
import os

DB_PATH     = "database/inventory.db"
SCHEMA_PATH = "database/schema.sql"


def init_db():
    # ── make sure database/ folder exists ──
    os.makedirs("database", exist_ok=True)

    # ── read schema ──
    if not os.path.exists(SCHEMA_PATH):
        print(f"ERROR: {SCHEMA_PATH} not found. Are you running from pharma-retailer-ai/?")
        return

    with open(SCHEMA_PATH, "r") as f:
        schema_sql = f.read()

    # ── connect and execute ──
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Enable foreign key enforcement
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Run the entire schema
    cursor.executescript(schema_sql)
    conn.commit()

    # ── verify tables were created ──
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    tables = [row[0] for row in cursor.fetchall()]

    print(f"\nDatabase created at: {DB_PATH}")
    print(f"Tables created ({len(tables)}):")
    for t in tables:
        cursor.execute(f"PRAGMA table_info({t});")
        cols = cursor.fetchall()
        print(f"  ✓ {t:30s} ({len(cols)} columns)")

    conn.close()
    print("\nDatabase ready. You can now start building modules.")


if __name__ == "__main__":
    init_db()
