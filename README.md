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

### An end-to-end AI system that automatically contacts wholesalers, parses Hindi/Hinglish replies, and generates purchase orders — replacing manual phone calls with an autonomous LangGraph agent.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react&logoColor=black)](https://reactjs.org)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-3.4-38B2AC?style=flat&logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent-FF6B00?style=flat)](https://langchain-ai.github.io/langgraph)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_DB-8B5CF6?style=flat)](https://chromadb.com)
[![Gemini](https://img.shields.io/badge/Gemini-Flash_API-4285F4?style=flat&logo=google&logoColor=white)](https://aistudio.google.com)
[![Hugging Face](https://img.shields.io/badge/🤗%20Hugging%20Face-Spaces_Backend-yellow)](https://huggingface.co/spaces/SDangi007/pharmai-backend)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat)](LICENSE)

> **Deployable to cloud (Hugging Face Spaces + Vercel) or run locally on your machine. All tools are open source and free.**

</div>

---

## What This Project Does

Medicine ordering for retail pharmacies in India is often a slow, manual process. When a customer asks for an out-of-stock medicine, the retailer calls wholesalers one by one, waits for replies in Hindi or Hinglish, negotiates prices, and writes purchase orders by hand.

**PharmAI automates the entire process:**

```
Customer asks for out-of-stock medicine
        ↓
M1 — Semantic search identifies the medicine and its manufacturer
        ↓
M2 — Stock check confirms the medicine is not available or low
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
| Vector Search | ChromaDB + HuggingFace all-MiniLM-L6-v2 | Semantic medicine search across 11,498 Indian medicines |
| Database | SQLite | Inventory, orders, wholesalers, prescriptions |
| AI Agent | LangGraph StateGraph | 6-node autonomous ordering pipeline |
| LLM | Gemini Flash (free tier) | Hindi/Hinglish reply parsing + prescription OCR extraction |
| OCR | Tesseract | Prescription image → raw text |
| PDF | ReportLab | Professional purchase order generation |
| Backend | FastAPI + Uvicorn | 30+ REST endpoints across 8 modules |
| Frontend | React 18 + Vite + Tailwind CSS | Dashboard with instant Dark / Light mode & live API status |
| Cloud Hosting | Hugging Face Spaces + Vercel | Production cloud deployment with ZeroGPU support |
| Notifications | Twilio WhatsApp (or simulated) | Retailer alerts on order events |

---

## System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│              REACT FRONTEND (Vite / Vercel)                      │
│   Search · Inventory · Order · Prescription · History · Theme    │
└───────────────────────────┬──────────────────────────────────────┘
                            │ REST API calls (CORS enabled)
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│          FASTAPI BACKEND (Hugging Face Spaces / Local)           │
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

**Endpoints:** `POST /api/inventory/add` · `GET /api/inventory/all` · `PUT /api/inventory/{id}` · `DELETE /api/inventory/{id}` · `GET /api/inventory/check`

---

### M3 — Wholesaler Mapping Engine

**What it does:** Maps medicine → manufacturer → wholesalers who stock that manufacturer.

**Implementation:**
- Two SQLite tables: `wholesalers` and `wholesaler_companies`
- `get_wholesalers_for_medicine(name)` chains M1 (get manufacturer) → query wholesaler_companies
- Built-in simulator endpoint for demo: `POST /api/simulator/wholesaler-reply`
- Simulator exposes `GET /api/simulator/order-request-id?session_id=xxx` for the React frontend to fetch the correct order request ID before posting a reply

**Seeded with:** Clean fictional regional wholesalers mapped to real manufacturer names from the dataset.

---

### M4 — Agentic AI Ordering System

**What it does:** The core autonomous agent. A LangGraph StateGraph that runs 6 nodes to negotiate and complete an order.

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
- Session pre-registered before thread starts to eliminate race conditions
- Hindi/Hinglish reply parsing: `"haan bhai, 10 strip, 98 rupaye"` → `{available: true, quantity: 10, price: 98.0}`
- Rule-based fallback parser works without Gemini API key

**Endpoints:** `POST /api/agent/order` · `GET /api/agent/status/{session_id}`

---

### M5 — Order Placer + PDF Generator

**What it does:** Confirms the winning wholesaler's order and generates a professional PDF purchase order.

**Implementation:**
- Reads winner data M4 left in the DB
- Generates PDF using ReportLab with shop header, FROM/TO addresses, itemised table, signature area, and PharmAI footer
- Shop details configurable via `.env`
- PDFs saved to `data/orders/order_{id}.pdf`
- *Mark Delivered* on the React frontend automatically adds the medicine to M2 inventory with a 25% selling price markup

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
7. Displays similar medicine alternatives automatically if no wholesalers stock the requested brand

**Endpoint:** `POST /api/prescriptions/upload` (multipart form with image file)

---

### M7 — React Frontend Dashboard

**What it does:** Modern web dashboard for all 5 core workflows with responsive UI and full theme support.

**Pages:**
| Page | Features |
|---|---|
| 🔍 Search Medicine | Searches inventory first, then ChromaDB. Auto stock status on every result. |
| 📦 My Inventory | Add/edit/delete inline. Expiry color coding. Low stock indicators. |
| 🤖 Order Medicine | AI agent with live progress loader. Wholesaler reply simulator modal. PDF download. |
| 📋 Prescription | Upload image, visual in-stock/missing badges, per-medicine agent trackers, generic alternatives. |
| 📜 Order History | Mark Delivered (auto-adds to inventory). Edit/delete wholesalers inline. PDF downloads. |

**Theme & UI Capabilities:**
- **Instant Dark & Light Mode Toggle**: Located in the top navbar next to the live Online/Offline indicator.
- **Persistent Preferences**: Saves state in `localStorage` with zero-flicker system theme fallback.
- **Tech Stack**: React 18 + Vite + Tailwind CSS (`darkMode: 'class'`) + React Router + Axios + react-hot-toast + Lucide icons.

---

### M8 — Notifications

**What it does:** Notifies the retailer when key events happen.

**Two modes controlled by `USE_TWILIO` in `.env`:**
- `false` (default) — logs to `notifications.log` and `notification_log` DB table
- `true` — sends real WhatsApp messages via Twilio sandbox

**Triggers:**
- Wholesaler replied → called from M4 `flag_first_responder_node`
- Order confirmed → called from M5 `confirm_order`
- Expiry alert & low stock alert → called via `POST /api/notify/run-daily-check`

---

## Development Journey — Issues Solved

This project was built iteratively. Here is a log of major issues identified and resolved during development:

### Phase 1 — Streamlit Prototype to React Migration
- Streamlit rerun on button clicks caused navigation and state resets.
- Rebuilt from scratch with React 18 + Vite + Tailwind CSS for independent tab navigation and parallel stock queries.

### Phase 2 — Agent Race Conditions & Polling
- Fixed race condition where frontend polling returned 404 "session starting" by pre-registering session IDs in memory before the agent thread starts.
- Simulator modal now fetches accurate `order_request_id` directly before dispatching replies.

### Phase 3 — Inventory & Search Accuracy
- Priority Search: Searches local inventory first, ChromaDB second. Inventory matches appear at the top with a `📦 Your Inventory` badge.
- Stock threshold logic: `check_stock_node` compares `quantity >= quantity_needed` instead of simply checking if stock $> 0$.

### Phase 4 — Dark Mode & Complete Visual Redesign
- Configured Tailwind CSS `darkMode: 'class'` across the entire component tree.
- Fully adapted cards, text, inputs, dropdowns, badges, and modals for both dark charcoal (`slate-900`/`slate-950`) and crisp light themes.
- Added smooth theme toggle button directly adjacent to the Online/Offline status indicator in the top navbar.

### Phase 5 — Cloud Deployment & Data Privacy
- **FastAPI Backend on Hugging Face Spaces**: Configured via Gradio SDK (`app.py`), Tesseract dependencies in `packages.txt`, and ZeroGPU compatibility.
- **Frontend on Vercel**: Configured with dynamic `VITE_API_URL` environment binding and client-side routing rewrites (`vercel.json`).
- **Privacy & Safety**: Sanitized all dummy seed data into fictional demo representations (`Fictional MediCare Pharmacy`, fictional addresses and phone numbers) to ensure privacy for open-source portfolios.

---

## Running Locally

### Prerequisites

- Python 3.10 or higher
- Node.js LTS — https://nodejs.org
- Tesseract OCR — https://github.com/UB-Mannheim/tesseract/wiki
  - Install to `C:\Program Files\Tesseract-OCR\` (Windows)
- Gemini API key — https://aistudio.google.com (free)
- Kaggle medicine dataset — https://www.kaggle.com/datasets/singhnavjot2062001/11000-medicine-details

---

### Setup (One Time)

**Step 1 — Clone the project**
```bash
git clone https://github.com/ShreyanshDangi/RetailPharma-AI-Assistant.git
cd RetailPharma-AI-Assistant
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
SHOP_NAME=Fictional MediCare Pharmacy
SHOP_ADDRESS=Plot 42, Sector 9, Fictional Zone, New Delhi 110099
SHOP_PHONE=+91 99999 00000
SHOP_LICENSE_NO=DL-DEMO-2026-99999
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

**Step 7 — Install React dependencies**
```bash
cd modules\m7_frontend
npm install
cd ..\..
```

---

### Running (Every Time)

You need **two terminals open simultaneously**.

**Terminal 1 — FastAPI Backend**
```bash
venv\Scripts\activate
uvicorn api.main:app --reload --port 8000
```

**Terminal 2 — React Frontend**
```bash
cd modules\m7_frontend
npm run dev
```

* React Dashboard: `http://localhost:5173`
* Swagger API Docs: `http://localhost:8000/docs`

---

## Complete End-to-End Test

To verify every module is working:

1. **Search**: Go to `http://localhost:5173` → type `dolo` → Dolo 650 shows `✅ In stock — 50 units`.
2. **Order**: Go to Order Medicine → type `Ofloxacin`, quantity `10` → Find Wholesalers → shows matched suppliers.
3. **AI Ordering**: Click *Start AI Ordering* → wait for loader → click *Reply as Wholesaler* → enter price ₹85 → Send Reply.
4. **Confirmation**: Within 10 seconds: 🎯 Reply Received → Confirm Order & Generate PDF → PDF downloads with shop header.
5. **Inventory Update**: Go to Order History → click *Mark Delivered* → Ofloxacin is added to inventory automatically.
6. **Prescription OCR**: Go to Prescription → upload image → medicines extracted → in-stock shown in green, missing shown in red.
7. **Theme Toggle**: Click the Sun / Moon icon in the top navbar $\rightarrow$ switches smoothly between Dark and Light modes.

---

## API Reference

Full interactive documentation available at **`/docs`**.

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

## Acknowledgements

- [Kaggle — 11,000 Medicine Details](https://www.kaggle.com/datasets/singhnavjot2062001/11000-medicine-details) — Medicine dataset
- [HuggingFace — sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) — Free CPU embedding model
- [LangChain / LangGraph](https://langchain-ai.github.io/langgraph) — Agent orchestration framework
- [Google Gemini API](https://aistudio.google.com) — Free LLM API for Hindi/Hinglish reply parsing
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) — Open-source OCR engine
- [ChromaDB](https://chromadb.com) — Vector database for semantic search
- [ReportLab](https://reportlab.com) — PDF generation engine

---

## License

This project is licensed under the MIT License.

---

<div align="center">

Built by **Shreyansh Dangi**

</div>
