-- =============================================================
-- schema.sql — PharmAI Complete Database Schema
-- =============================================================
-- This file defines ALL tables used across all 8 modules.
-- Run this once using: python database/init_db.py
-- Database file will be created at: database/inventory.db
-- =============================================================


-- ─────────────────────────────────────────────────────────────
-- MODULE 2 — Retailer Inventory
-- Your shop's own medicine stock
-- ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS inventory (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_name   TEXT    NOT NULL,
    salt_composition TEXT   DEFAULT '',
    manufacturer    TEXT    DEFAULT '',
    quantity        INTEGER NOT NULL DEFAULT 0,
    expiry_date     TEXT    NOT NULL,       -- ISO format: YYYY-MM-DD
    purchase_price  REAL    NOT NULL DEFAULT 0.0,
    selling_price   REAL    NOT NULL DEFAULT 0.0,
    created_at      TEXT    DEFAULT (datetime('now')),
    updated_at      TEXT    DEFAULT (datetime('now'))
);

-- Fast lookup by name
CREATE INDEX IF NOT EXISTS idx_inventory_name
    ON inventory (medicine_name);

-- Fast expiry date queries (for alerts)
CREATE INDEX IF NOT EXISTS idx_inventory_expiry
    ON inventory (expiry_date);


-- ─────────────────────────────────────────────────────────────
-- MODULE 3 — Wholesaler Mapping
-- Local wholesalers and which companies they stock
-- ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS wholesalers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    address         TEXT    DEFAULT '',
    whatsapp_number TEXT    NOT NULL,
    email           TEXT    DEFAULT '',
    is_active       INTEGER DEFAULT 1,     -- 1 = active, 0 = inactive
    created_at      TEXT    DEFAULT (datetime('now'))
);

-- Which pharmaceutical companies does each wholesaler stock?
-- One wholesaler can stock many companies (one row per company)
CREATE TABLE IF NOT EXISTS wholesaler_companies (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    wholesaler_id   INTEGER NOT NULL REFERENCES wholesalers(id) ON DELETE CASCADE,
    company_name    TEXT    NOT NULL       -- must match manufacturer name in ChromaDB
);

CREATE INDEX IF NOT EXISTS idx_wc_company
    ON wholesaler_companies (company_name);

CREATE INDEX IF NOT EXISTS idx_wc_wholesaler
    ON wholesaler_companies (wholesaler_id);


-- ─────────────────────────────────────────────────────────────
-- MODULE 3 — Wholesaler Replies (from simulator)
-- Stores replies YOU post manually to simulate wholesalers
-- ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS wholesaler_replies (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    wholesaler_id    INTEGER NOT NULL REFERENCES wholesalers(id),
    order_request_id INTEGER,              -- links to order_requests.id (M4)
    medicine_name    TEXT    NOT NULL,
    available        INTEGER NOT NULL,     -- 1 = yes, 0 = no
    quantity         INTEGER DEFAULT 0,
    price            REAL    DEFAULT 0.0,  -- price per unit in INR
    raw_message      TEXT    DEFAULT '',   -- the Hindi/Hinglish reply text
    replied_at       TEXT    DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_replies_order
    ON wholesaler_replies (order_request_id);


-- ─────────────────────────────────────────────────────────────
-- MODULE 4 — Order Requests (created by the AI agent)
-- One row per wholesaler contacted for a medicine
-- ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS order_requests (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_name   TEXT    NOT NULL,
    quantity        INTEGER NOT NULL,
    wholesaler_id   INTEGER NOT NULL REFERENCES wholesalers(id),
    status          TEXT    DEFAULT 'pending',
    -- status values: pending | replied | confirmed | cancelled
    session_id      TEXT    NOT NULL,      -- groups all requests for one ordering session
    sent_at         TEXT    DEFAULT (datetime('now')),
    replied_at      TEXT,
    confirmed_at    TEXT
);

CREATE INDEX IF NOT EXISTS idx_oreq_session
    ON order_requests (session_id);

CREATE INDEX IF NOT EXISTS idx_oreq_status
    ON order_requests (status);


-- ─────────────────────────────────────────────────────────────
-- MODULE 5 — Confirmed Orders
-- Final placed orders after wholesaler replies
-- ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS orders (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    order_request_id INTEGER NOT NULL REFERENCES order_requests(id),
    session_id       TEXT    NOT NULL,
    wholesaler_id    INTEGER NOT NULL REFERENCES wholesalers(id),
    medicine_name    TEXT    NOT NULL,
    quantity         INTEGER NOT NULL,
    price_per_unit   REAL    NOT NULL,
    total_amount     REAL    NOT NULL,
    status           TEXT    DEFAULT 'confirmed',
    -- status values: confirmed | delivered | cancelled
    pdf_path         TEXT    DEFAULT '',   -- path to generated PDF
    notes            TEXT    DEFAULT '',   -- optional order notes
    created_at       TEXT    DEFAULT (datetime('now')),
    delivered_at     TEXT
);

CREATE INDEX IF NOT EXISTS idx_orders_session
    ON orders (session_id);

CREATE INDEX IF NOT EXISTS idx_orders_status
    ON orders (status);


-- ─────────────────────────────────────────────────────────────
-- MODULE 6 — Prescriptions
-- Uploaded prescription images and extracted medicine info
-- ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS prescriptions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name       TEXT    DEFAULT 'Unknown',
    image_path          TEXT    NOT NULL,          -- path inside data/prescriptions/
    raw_ocr_text        TEXT    DEFAULT '',
    extracted_medicines TEXT    DEFAULT '[]',       -- JSON array string
    -- format: [{"medicine_name":"..","dosage":"..","in_stock":true,"quantity_available":5}]
    auto_order_triggered INTEGER DEFAULT 0,         -- 1 if auto-order was triggered
    created_at          TEXT    DEFAULT (datetime('now'))
);


-- ─────────────────────────────────────────────────────────────
-- MODULE 8 — Notification Log
-- Keeps a record of all notifications sent (or simulated)
-- ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS notification_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    type        TEXT    NOT NULL,  -- wholesaler_replied | order_confirmed | expiry_alert
    message     TEXT    NOT NULL,
    sent_via    TEXT    DEFAULT 'log',  -- log | twilio
    status      TEXT    DEFAULT 'sent',
    created_at  TEXT    DEFAULT (datetime('now'))
);
