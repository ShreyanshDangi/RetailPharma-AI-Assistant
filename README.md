---
title: RetailPharma AI Assistant API
emoji: 💊
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
---
<div align="center">

# PharmAI — AI-Powered Medicine Retailer System

### An end-to-end AI system that automatically contacts wholesalers, parses Hindi/Hinglish replies, and generates purchase orders — replacing manual phone calls with a LangGraph agent.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react&logoColor=black)](https://reactjs.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent-FF6B00?style=flat)](https://langchain-ai.github.io/langgraph)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_DB-8B5CF6?style=flat)](https://chromadb.com)
[![Gemini](https://img.shields.io/badge/Gemini-Flash_API-4285F4?style=flat&logo=google&logoColor=white)](https://aistudio.google.com)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat)](LICENSE)

> **Runs locally on your machine — no cloud required. All tools are free.**

</div>

---

## What This Project Does

Medicine ordering for retail pharmacies in India is a manual process. When a customer asks for an out-of-stock medicine, the retailer calls wholesalers one by one, waits for replies in Hindi or Hinglish, negotiates prices, and writes purchase orders by hand.

**PharmAI automates the entire process:**

```
Customer asks for out-of-stock medicine
        ↓
M1 — Semantic search identifies the medicine and its manufacturer
        ↓
M2 — Stock check confirms the medicine is not available
        ↓
M3 — Wholesaler mapping finds who stocks that manufacturer
        ↓
M4 — LangGraph agent sends requests and waits for wholesaler replies
        ↓
Gemini Flash parses Hindi/Hinglish reply → extracts price and availability
        ↓
M5 — First responder wins → purchase order PDF auto-generated
        ↓
M8 — WhatsApp notification sent to retailer
```

**For prescriptions:**
```
Customer hands over prescription
        ↓
M6 — Tesseract OCR reads the prescription image
        ↓
Gemini extracts medicine names, dosages, frequencies
        ↓
Each medicine checked against M2 inventory
        ↓
Out-of-stock medicines automatically trigger M4 ordering agent
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Vector Search | ChromaDB + HuggingFace all-MiniLM-L6-v2 | Semantic medicine search across 11,498 medicines |
| Database | SQLite | Inventory, orders, wholesalers, prescriptions |
| AI Agent | LangGraph StateGraph | 6-node autonomous ordering pipeline |
| LLM | Gemini Flash (free tier) | Hindi/Hinglish reply parsing + prescription OCR extraction |
| OCR | Tesseract | Prescription image → raw text |
| PDF | ReportLab | Professional purchase order generation |
| Backend | FastAPI | 30+ REST endpoints across 8 modules |
| Frontend | React 18 + Vite + Tailwind CSS | Professional dashboard with light theme |
| Notifications | Twilio WhatsApp (simulated) | Retailer alerts on order events |

**Cost: ₹0 — every tool is free or open source.**

---

## System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                    REACT FRONTEND (port 5173)                    │
│   Search · Inventory · Order · Prescription · Order History      │
└───────────────────────────┬──────────────────────────────────────┘
                            │ REST API calls
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                   FASTAPI BACKEND (port 8000)                    │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────────┐  │
│  │    M1    │  │    M2    │  │    M3    │  │       M4       │  │
│  │ChromaDB  │  │Inventory │  │Wholesaler│  │ LangGraph Agent│  │
│  │11,498 med│  │  SQLite  │  │ Mapping  │  │  6-node graph  │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────────────┘  │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────────┐  │
│  │    M5    │  │    M6    │  │    M7    │  │       M8       │  │
│  │  Order   │  │Prescrip- │  │ React    │  │ Notifications  │  │
│  │PDF/Place │  │tion OCR  │  │Frontend  │  │   Twilio/Log   │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────────────┘  │
└───────────┬──────────────────────────────┬───────────────────────┘
            │                              │
            ▼                              ▼
   ┌─────────────────┐           ┌──────────────────┐
   │  SQLite DB      │           │   ChromaDB       │
   │  inventory.db   │           │   data/chroma_db │
   │  8 tables       │           │  11,498 vectors  │
   └─────────────────┘           └──────────────────┘
```

---

## Module Breakdown

### M1 — Medicine Knowledge Base

**What it does:** Semantic search across 11,498 medicines from the Kaggle dataset. Understands brand names, salt compositions, manufacturers, and use cases.

**Implementation:**
- Each medicine embedded as `brand_name + salt + manufacturer` using HuggingFace `sentence-transformers/all-MiniLM-L6-v2` (runs on CPU, free)
- Stored in ChromaDB persisted to `data/chroma_db/`
- One-time ingestion takes ~4 minutes, then instant on every restart

**Key functions:**
- `search_medicine(query)` — returns top 5 semantic matches
- `get_manufacturer_for_medicine(name)` — used by M3 for wholesaler lookup
- `validate_medicine_name(name)` — used by M6 prescription checker

**Endpoint:** `GET /api/medicines/search?q=paracetamol`

---

### M2 — Retailer Inventory

**What it does:** Full CRUD management of the shop's medicine stock. Every other module calls this before taking action.

**Implementation:**
- SQLite with `inventory` table: medicine_name, salt, quantity, expiry_date, purchase_price, selling_price, manufacturer
- `check_stock(medicine_name, quantity_needed)` — compares available quantity against what is needed, not just whether any stock exists
- Expiry alerts for medicines expiring within 30 days
- Low stock alerts for medicines below 10 units

**Key design decision:** `check_stock` was updated to check `quantity >= quantity_needed`. Earlier it returned "in stock" even when 100 units were available but 1000 were needed — this was fixed during development.

**Endpoints:** `POST /api/inventory/add` · `GET /api/inventory/all` · `PUT /api/inventory/{id}` · `DELETE /api/inventory/{id}` · `GET /api/inventory/check`

---

### M3 — Wholesaler Mapping Engine

**What it does:** Maps medicine → manufacturer → wholesalers who stock that manufacturer.

**Implementation:**
- Two SQLite tables: `wholesalers` and `wholesaler_companies`
- `get_wholesalers_for_medicine(name)` chains M1 (get manufacturer) → query wholesaler_companies
- Built-in simulator endpoint for demo: `POST /api/simulator/wholesaler-reply`
- Simulator also exposes `GET /api/simulator/order-request-id?session_id=xxx` for the React frontend to fetch the correct order request ID before posting a reply

**Seeded with:** 5 Jaipur-area dummy wholesalers mapped to real manufacturer names from the Kaggle dataset

---

### M4 — Agentic AI Ordering System

**What it does:** The core of the project. A LangGraph StateGraph that autonomously runs 6 nodes to complete an order.

**Agent graph:**

```
check_stock_node
      ↓ (not in stock or insufficient quantity)
find_wholesalers_node
      ↓ (wholesalers found)
send_requests_node
      ↓
wait_for_reply_node  ←── polls DB every 10 seconds, up to 10 minutes
      ↓ (reply received)
parse_reply_node  ←── Gemini Flash parses Hindi/Hinglish
      ↓
flag_first_responder_node  ←── marks winner, cancels others
```

**Key implementation details:**
- Runs in a background thread so the API returns the `session_id` immediately
- `_sessions` dict updated after every node so the React frontend sees live progress
- Session pre-registered before thread starts to eliminate race conditions (404 errors during polling)
- Hindi/Hinglish reply parsing: `"haan bhai, 10 strip, 98 rupaye"` → `{available: true, quantity: 10, price: 98.0}`
- Rule-based fallback parser works without Gemini API key

**Endpoints:** `POST /api/agent/order` · `GET /api/agent/status/{session_id}`

---

### M5 — Order Placer + PDF Generator

**What it does:** Confirms the winning wholesaler's order and generates a professional PDF purchase order.

**Implementation:**
- Reads winner data M4 left in the DB
- Generates PDF using ReportLab with shop header, FROM/TO addresses, itemised table, signature area, and PharmAI footer
- Shop details (name, address, license number, phone) configurable via `.env`
- PDFs saved to `data/orders/order_{id}.pdf`
- Mark Delivered on the React frontend automatically adds the medicine to M2 inventory with 25% selling price markup

**Endpoints:** `POST /api/orders/confirm/{order_request_id}` · `GET /api/orders/download-pdf/{order_id}` · `GET /api/orders/all` · `PUT /api/orders/{id}/status`

---

### M6 — Prescription Reader

**What it does:** Reads a prescription image, extracts medicines with dosages, checks stock, and auto-triggers ordering for missing medicines.

**Pipeline:**
1. Tesseract OCR with image pre-processing (contrast boost, sharpening, resize to ≥1200px)
2. Tries Hindi+English OCR first, falls back to English-only if Hindi pack not installed
3. Gemini Flash extracts structured medicine list from messy OCR text (handles abbreviations: Tab, Cap, BD, TDS, OD, 1-0-1 dosage patterns)
4. Rule-based fallback extractor works without Gemini
5. Each extracted medicine checked against M2 `check_stock()`
6. `auto_order=true` triggers M4 agent for each out-of-stock medicine

**Endpoint:** `POST /api/prescriptions/upload` (multipart form with image file)

---

### M7 — React Frontend Dashboard

**What it does:** Professional web dashboard for all 5 workflows.

**Pages:**
| Page | Features |
|---|---|
| 🔍 Search Medicine | Searches inventory first, then ChromaDB. Auto stock status on every result. |
| 📦 My Inventory | Add/edit/delete inline. Expiry colour coding. Low stock indicators. |
| 🤖 Order Medicine | AI agent with live loader. Wholesaler reply modal. PDF download. |
| 📋 Prescription | Upload image, see green/red results, per-medicine agent trackers, similar medicine alternatives. |
| 📜 Order History | Mark Delivered (auto-adds to inventory). Edit/delete wholesalers inline. |

**Tech:** React 18 + Vite + Tailwind CSS + React Router + Axios + react-hot-toast

---

### M8 — Notifications

**What it does:** Notifies the retailer when key events happen.

**Two modes controlled by `USE_TWILIO` in `.env`:**
- `false` (default) — logs to `notifications.log` and `notification_log` DB table
- `true` — sends real WhatsApp messages via Twilio sandbox (free trial)

**Triggers:**
- Wholesaler replied → called from M4 `flag_first_responder_node`
- Order confirmed → called from M5 `confirm_order`
- Expiry alert → called manually or via `POST /api/notify/run-daily-check`
- Low stock alert → same

---

## Development Journey — Issues Solved

This project was built iteratively. Here is a complete log of every issue identified and resolved during development.

### Phase 1 — Streamlit Frontend (8 UI Issues Fixed)

| # | Issue | Fix |
|---|---|---|
| 1 | Quantity field on Search page had no purpose | Removed — search page is for finding medicines only |
| 2 | Mark Delivered did not update inventory | Added `_add_to_inventory()` — auto-adds delivered medicine to M2 stock |
| 3 | Add Medicine form always visible, cluttered the page | Wrapped in `st.expander("➕ Add New Medicine")` |
| 4 | Live agent tracker showed 6 detailed technical steps | Replaced with clean centered loader card with status message |
| 5 | Wholesaler simulator appeared below the page — easy to miss | Converted to `st.dialog` modal with blurred background |
| 6 | Simulator had a quantity field that duplicated the retailer's input | Removed — wholesaler quantity auto-set to retailer's requested quantity |
| 7 | Stock status required clicking "Check Stock" per medicine | Stock status shown automatically on page load for all results in parallel |
| 8 | No way to edit or delete wholesalers | Added inline edit form and delete button per wholesaler |

### Phase 2 — Migration from Streamlit to React

Rebuilt the entire M7 frontend from Streamlit to React 18 + Vite + Tailwind CSS.

**Reasons for migration:**
- Streamlit reruns the full page on every button click — causes navigation resets
- No proper URL routing — page state lost on browser refresh
- Cannot do parallel API calls — stock status checked sequentially, not simultaneously
- Limited modal support — `st.dialog` has internal rerender limitations
- Not production-credible for a portfolio project

**Key React-specific bugs fixed during migration:**

| # | Issue | Fix |
|---|---|---|
| 1 | Clicking Find Wholesalers reset navigation to Search page | Switched from `st.radio` to `session_state["current_page"]` for stable navigation |
| 2 | Medicine name cleared on every button click | Stored medicine name in `session_state["order_medicine_input"]` — persists across reruns |
| 3 | Agent status returned 404 "session starting" | Pre-registered session in `_sessions` dict before starting background thread |
| 4 | Simulator modal sent `order_request_id: 0` | Added `GET /api/simulator/order-request-id?session_id=xxx` endpoint — React fetches correct ID before sending reply |
| 5 | Order All Missing started 3 agents but showed no progress | Built per-medicine `AgentTracker` component — each medicine has its own inline status tracker and reply form |
| 6 | Similar medicines shown before ordering (premature) | Similar medicines now appear only after agent reports `no_wholesalers` or `timed_out` |
| 7 | Order button on similar medicines did nothing visible | `sessions` dict tracks all agents including alternatives — `SingleAgentStatus` component renders inside each alternative card |

### Phase 3 — Logic Bug Fixes

| # | Issue | Fix |
|---|---|---|
| 1 | Searching "Dolo 650 Tablet" showed ChromaDB results instead of inventory | Search now queries inventory first, ChromaDB second — inventory matches appear at top with "📦 Your Inventory" badge |
| 2 | Having 100 units showed "already in stock" even when ordering 1000 | `check_stock_node` now compares `result.quantity >= quantity_needed` — insufficient stock triggers ordering |

### Phase 4 — UI Redesign

| # | Change | Detail |
|---|---|---|
| 1 | Dark theme → Light theme | Full white/slate palette replacing dark slate/indigo dark backgrounds |
| 2 | Vertical sidebar → Horizontal navbar | Logo left · nav links center · API status + alerts right · sticky top bar |

---

## Running Locally

### Prerequisites

- Python 3.10 or higher
- Node.js LTS — https://nodejs.org
- Tesseract OCR — https://github.com/UB-Mannheim/tesseract/wiki
  - Install to `C:\Program Files\Tesseract-OCR\` (Windows — do not change the path)
  - Also install Hindi language pack during setup for better prescription reading
- Gemini API key — https://aistudio.google.com (free)
- Kaggle medicine dataset — https://www.kaggle.com/datasets/singhnavjot2062001/11000-medicine-details

---

### Setup (one time)

**Step 1 — Clone or download the project**
```bash
cd pharma-retailer-ai
```

**Step 2 — Create virtual environment and install dependencies**
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip install exceptiongroup
```

**Step 3 — Configure environment**

Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_key_here
DATABASE_PATH=database/inventory.db
CHROMA_PATH=data/chroma_db
SHOP_NAME=ABC Medical Store
SHOP_ADDRESS=12, Gandhi Nagar, Jaipur, Rajasthan 302001
SHOP_PHONE=+91 9876543200
SHOP_LICENSE_NO=RJ-DL-2024-00123
USE_TWILIO=false
```

**Step 4 — Place the Kaggle CSV**
```
Download: medicine_details.csv from Kaggle
Place at: data/raw/medicine_details.csv
```

**Step 5 — Setup database**
```bash
python database/init_db.py
python database/seed_wholesalers.py
python database/seed_inventory.py
```

**Step 6 — Build ChromaDB knowledge base**
```bash
python scripts/clean_data.py
python scripts/ingest_to_chromadb.py
```
This takes 3–5 minutes and runs only once. Downloads the HuggingFace embedding model (~90MB).

**Step 7 — Verify ChromaDB**
```bash
python scripts/verify_chromadb.py
```
Should show top matches for test queries like "paracetamol fever", "azithromycin 500", "diabetes metformin".

**Step 8 — Install React dependencies**
```bash
cd modules\m7_frontend
npm install
cd ..\..
```

---

### Running (every time)

You need **two terminals open simultaneously**.

**Terminal 1 — FastAPI Backend**
```bash
cd pharma-retailer-ai
venv\Scripts\activate
uvicorn api.main:app --reload --port 8000
```

Wait for:
```
INFO:     Application startup complete.
```

**Terminal 2 — React Frontend**
```bash
cd pharma-retailer-ai
cd modules\m7_frontend
npm run dev
```

Wait for:
```
VITE ready
➜  Local:   http://localhost:5173/
```

---

### Access

| Service | URL |
|---|---|
| React Dashboard | http://localhost:5173 |
| FastAPI Swagger Docs | http://localhost:8000/docs |

---

## Complete End-to-End Test

To verify every module is working after setup:

**1.** Go to `http://localhost:5173` → Search Medicine → type `dolo` → Dolo 650 should show `✅ In stock — 50 units`

**2.** Go to Order Medicine → type `Ofloxacin`, quantity `10` → Find Wholesalers → should show Cipla Ltd + Sharma Medical Wholesale

**3.** Click Start AI Ordering → wait for loader → Reply as Wholesaler button appears → click it → fill price 85 → Send Reply

**4.** Within 10 seconds: 🎯 Reply Received → Confirm Order & Generate PDF → PDF downloads with your shop name

**5.** Go to Order History → order appears with ✅ Confirmed → click Mark Delivered → Ofloxacin added to inventory

**6.** Go to Prescription → upload a photo of a handwritten/printed prescription → medicines extracted → in-stock shown in green, out-of-stock in red

If all 6 steps complete without errors → all 8 modules are working correctly.

---

## API Reference

Full interactive documentation: **http://localhost:8000/docs**

| Method | Endpoint | Module | Description |
|---|---|---|---|
| `GET` | `/api/medicines/search?q=paracetamol` | M1 | Semantic medicine search |
| `GET` | `/api/inventory/all` | M2 | List all stock |
| `GET` | `/api/inventory/check?name=Dolo` | M2 | Check if medicine is in stock |
| `POST` | `/api/inventory/add` | M2 | Add medicine to stock |
| `GET` | `/api/wholesalers/for-medicine?name=Azithral` | M3 | Find wholesalers for a medicine |
| `POST` | `/api/simulator/wholesaler-reply` | M3 | Simulate wholesaler reply |
| `GET` | `/api/simulator/order-request-id?session_id=xxx` | M3 | Get order request ID for session |
| `POST` | `/api/agent/order` | M4 | Start AI ordering agent |
| `GET` | `/api/agent/status/{session_id}` | M4 | Poll agent status |
| `POST` | `/api/orders/confirm/{order_request_id}` | M5 | Confirm order + generate PDF |
| `GET` | `/api/orders/download-pdf/{order_id}` | M5 | Download PDF |
| `PUT` | `/api/orders/{id}/status` | M5 | Update order status (delivered) |
| `POST` | `/api/prescriptions/upload` | M6 | Upload and process prescription |
| `PUT` | `/api/wholesalers/update/{id}` | M3 | Edit wholesaler details |
| `POST` | `/api/notify/test` | M8 | Send test notification |
| `POST` | `/api/notify/run-daily-check` | M8 | Trigger expiry + low stock alerts |

---

## Project Structure

```
pharma-retailer-ai/
│
├── .env                          ← API keys and shop details
├── requirements.txt
├── HOW_TO_RUN.md
│
├── data/
│   ├── raw/                      ← Kaggle medicine CSV (place here)
│   ├── processed/                ← Cleaned data output
│   ├── chroma_db/                ← ChromaDB vector store (auto-created)
│   ├── orders/                   ← Generated PDF purchase orders
│   └── prescriptions/            ← Uploaded prescription images
│
├── database/
│   ├── schema.sql                ← 8-table SQLite schema
│   ├── init_db.py                ← Creates inventory.db
│   ├── seed_wholesalers.py       ← 5 dummy Jaipur wholesalers
│   ├── seed_inventory.py         ← 7 sample medicines
│   └── inventory.db              ← SQLite database (auto-created)
│
├── modules/
│   ├── m1_knowledge_base/        ← ChromaDB + HuggingFace search
│   │   ├── models.py
│   │   └── search.py
│   │
│   ├── m2_inventory/             ← Stock management
│   │   ├── crud.py
│   │   ├── models.py
│   │   └── alerts.py
│   │
│   ├── m3_wholesaler/            ← Wholesaler mapping + simulator
│   │   ├── crud.py
│   │   ├── mapper.py
│   │   └── models.py
│   │
│   ├── m4_agent/                 ← LangGraph 6-node ordering agent
│   │   ├── graph.py
│   │   ├── nodes.py
│   │   ├── reply_parser.py
│   │   └── models.py
│   │
│   ├── m5_order/                 ← Order confirmation + PDF
│   │   ├── order_placer.py
│   │   ├── pdf_generator.py
│   │   └── models.py
│   │
│   ├── m6_prescription/          ← Tesseract OCR + Gemini extraction
│   │   ├── ocr.py
│   │   ├── extractor.py
│   │   └── checker.py
│   │
│   ├── m7_frontend/              ← React 18 + Vite + Tailwind
│   │   ├── package.json
│   │   ├── vite.config.js
│   │   ├── index.html
│   │   └── src/
│   │       ├── App.jsx           ← Horizontal navbar + routing
│   │       ├── api.js            ← All API calls
│   │       └── pages/
│   │           ├── SearchMedicine.jsx
│   │           ├── Inventory.jsx
│   │           ├── OrderMedicine.jsx
│   │           ├── Prescription.jsx
│   │           └── OrderHistory.jsx
│   │
│   └── m8_notifications/         ← Twilio WhatsApp / log file
│       ├── whatsapp.py
│       ├── alerts.py
│       └── notification_hooks.py
│
├── api/
│   ├── main.py                   ← FastAPI app — all 8 routers mounted
│   └── routers/
│       ├── medicines.py
│       ├── inventory.py
│       ├── wholesalers.py
│       ├── simulator.py
│       ├── agent.py
│       ├── orders.py
│       ├── prescriptions.py
│       └── notifications.py
│
└── scripts/
    ├── clean_data.py             ← Processes Kaggle CSV
    ├── ingest_to_chromadb.py     ← Builds ChromaDB (run once)
    ├── verify_chromadb.py        ← Tests 10 search queries
    └── test_agent.py             ← End-to-end agent test
```

---

## Common Errors

| Error | Cause | Fix |
|---|---|---|
| `No module named 'exceptiongroup'` | Python 3.10 missing package | `pip install exceptiongroup` |
| `No module named 'api'` | Wrong folder | Run commands from inside `pharma-retailer-ai/` |
| `API server: offline` in browser | FastAPI not started | Run Terminal 1 command |
| `Session not found` (404) | Server restarted during active order | Click Start New Order to reset |
| Tesseract not found | Not installed or wrong path | Install to `C:\Program Files\Tesseract-OCR\` exactly |
| `gemini-1.5-flash not found` | Deprecated model | Change to `gemini-2.0-flash` in reply_parser.py and extractor.py |
| ChromaDB returns 0 results | Ingestion not run | Run `python scripts/ingest_to_chromadb.py` |
| PDF link 404 | Project folder moved | Do not rename or move the project folder |
| `FOREIGN KEY constraint failed` | Deleting wholesaler with linked records | Fixed in wholesalers.py — deletes related records first |

---

## Acknowledgements

- [Kaggle — 11,000 Medicine Details](https://www.kaggle.com/datasets/singhnavjot2062001/11000-medicine-details) — Medicine dataset used for ChromaDB ingestion
- [HuggingFace — sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) — Free CPU embedding model
- [LangChain / LangGraph](https://langchain-ai.github.io/langgraph) — Agent framework
- [Google Gemini Flash](https://aistudio.google.com) — Free LLM API for Hindi/Hinglish parsing
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) — Open source OCR engine
- [ChromaDB](https://chromadb.com) — Local vector database
- [ReportLab](https://reportlab.com) — PDF generation library

---

## License

This project is licensed under the MIT License.

---

<div align="center">

Built by **Shreyansh Dangi**

</div>

