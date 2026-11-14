---
title: PharmAI — AI Medicine Retailer Backend
emoji: 💊
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
license: mit
short_description: LangGraph agent that orders medicines from wholesalers and parses Hindi/Hinglish replies
---

> ⚙️ **The table above is Hugging Face Spaces configuration.** It tells the Space how to build and run the backend. The project documentation starts below.

<div align="center">

# 💊 PharmAI — AI-Powered Medicine Retailer System

### An end-to-end AI system that automatically contacts wholesalers, parses Hindi/Hinglish replies, and generates purchase orders — replacing manual phone calls with an autonomous LangGraph agent.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react&logoColor=black)](https://reactjs.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent-FF6B00?style=flat)](https://langchain-ai.github.io/langgraph)
[![Gemini](https://img.shields.io/badge/Gemini-Flash_API-4285F4?style=flat&logo=google&logoColor=white)](https://aistudio.google.com)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat)](LICENSE)

[🚀 **Live Demo (Frontend)**](https://retail-pharma-ai-assistant-ddyk.vercel.app) · [🤗 **API Backend (Hugging Face)**](https://huggingface.co/spaces/SDangi007/pharmai-backend) · [📖 **API Docs**](https://SDangi007-pharmai-backend.hf.space/docs)

> **Deployable to the cloud (Hugging Face Spaces + Vercel) or runnable locally. All tools are open source and free.**

</div>

---

## Table of Contents

- [What This Project Does](#what-this-project-does)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [System Architecture](#system-architecture)
- [Module Breakdown](#module-breakdown)
- [Project Structure](#project-structure)
- [Database Schema](#database-schema)
- [Design Decisions](#design-decisions)
- [Running Locally](#running-locally)
- [Environment Variables](#environment-variables)
- [Complete End-to-End Test](#complete-end-to-end-test)
- [Testing](#testing)
- [API Reference](#api-reference)
- [Troubleshooting](#troubleshooting)
- [Limitations and Future Work](#limitations-and-future-work)
- [Development Journey](#development-journey)
- [Contributing](#contributing)
- [Disclaimer](#disclaimer)
- [Acknowledgements](#acknowledgements)
- [License](#license)
- [Author](#author)

---

## What This Project Does

Medicine ordering for retail pharmacies in India is often a slow, manual process. When a customer asks for an out-of-stock medicine, the retailer calls wholesalers one by one, waits for replies in Hindi or Hinglish, negotiates prices, and writes purchase orders by hand.

**PharmAI automates the entire process:**

```mermaid
flowchart TD
    A["Customer asks for out-of-stock medicine"] --> B["M1: Semantic search identifies medicine and manufacturer"]
    B --> C["M2: Stock check confirms medicine is unavailable or low"]
    C --> D["M3: Wholesaler mapping finds who stocks that manufacturer"]
    D --> E["M4: LangGraph agent sends requests and waits for replies"]
    E --> F["Gemini Flash parses Hindi/Hinglish reply: price and availability"]
    F --> G["M5: First responder wins, purchase order PDF generated"]
    G --> H["M8: WhatsApp notification sent to retailer"]
```

**For prescriptions:**

```mermaid
flowchart TD
    A["Customer hands over prescription"] --> B["M6: Tesseract OCR reads the image"]
    B --> C["Gemini extracts medicine names, dosages, frequencies"]
    C --> D["Each medicine checked against M2 inventory"]
    D --> E["Out-of-stock medicines trigger the M4 ordering agent"]
```

---

## Key Features

- 🔍 **Semantic medicine search** across 11,498 Indian medicines (brand, salt, manufacturer)
- 🤖 **Autonomous ordering agent** built as a 6-node LangGraph state machine
- 🗣️ **Hindi/Hinglish understanding** — `"haan bhai, 10 strip, 98 rupaye"` becomes structured data
- 📋 **Prescription OCR** with automatic stock check and auto-ordering for missing medicines
- 📄 **Professional purchase order PDFs** generated with ReportLab
- 📦 **Smart inventory** with expiry alerts (30 days) and low-stock alerts (under 10 units)
- 🔔 **WhatsApp notifications** via Twilio, or simulated logging for local use
- 🌗 **Instant dark/light mode** with persistent preference
- ☁️ **Cloud-ready** on Hugging Face Spaces and Vercel, with a rule-based fallback that works without a Gemini key

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Vector Search | ChromaDB + HuggingFace all-MiniLM-L6-v2 | Semantic medicine search across 11,498 Indian medicines |
| Database | SQLite | Inventory, orders, wholesalers, prescriptions |
| AI Agent | LangGraph StateGraph | 6-node autonomous ordering pipeline |
| LLM | Gemini Flash (free tier) | Hindi/Hinglish reply parsing + prescription extraction |
| OCR | Tesseract | Prescription image → raw text |
| PDF | ReportLab | Professional purchase order generation |
| Backend | FastAPI + Uvicorn | 30+ REST endpoints across 8 modules |
| Frontend | React 18 + Vite + Tailwind CSS | Dashboard with Dark / Light mode and live API status |
| Cloud Hosting | Hugging Face Spaces + Vercel | Production deployment |
| Notifications | Twilio WhatsApp (or simulated) | Retailer alerts on order events |

---

## System Architecture

```mermaid
flowchart TB
    FE["React Frontend (Vite / Vercel)<br/>Search · Inventory · Order · Prescription · History · Theme"]
    FE -->|"REST API calls (CORS enabled)"| BE

    subgraph BE["FastAPI Backend (Hugging Face Spaces / Local)"]
        M1["M1<br/>ChromaDB<br/>11,498 medicines"]
        M2["M2<br/>Inventory<br/>SQLite"]
        M3["M3<br/>Wholesaler<br/>Mapping"]
        M4["M4<br/>LangGraph Agent<br/>6-node graph"]
        M5["M5<br/>Order<br/>PDF / Place"]
        M6["M6<br/>Prescription<br/>OCR"]
        M7["M7<br/>React<br/>Frontend"]
        M8["M8<br/>Notifications<br/>Twilio / Log"]
    end

    BE --> SQL[("SQLite DB<br/>inventory.db")]
    BE --> CH[("ChromaDB<br/>data/chroma_db<br/>11,498 vectors")]
```

---

## Module Breakdown

### M1 — Medicine Knowledge Base

**What it does:** Semantic search across 11,498 medicines from the Kaggle dataset. Understands brand names, salt compositions, manufacturers, and use cases.

**Implementation:**
- Each medicine is embedded as `brand_name + salt + manufacturer` using HuggingFace `sentence-transformers/all-MiniLM-L6-v2` (runs on CPU, free)
- Stored in ChromaDB, persisted to `data/chroma_db/`
- One-time ingestion takes about 4 minutes, then it is instant on every restart

**Key functions:**
- `search_medicine(query)` — returns the top 5 semantic matches
- `get_manufacturer_for_medicine(name)` — used by M3 for wholesaler lookup
- `validate_medicine_name(name)` — used by the M6 prescription checker

**Endpoint:** `GET /api/medicines/search?q=paracetamol`

---

### M2 — Retailer Inventory

**What it does:** Full CRUD management of the shop's medicine stock. Every other module calls this before taking action.

**Implementation:**
- SQLite `inventory` table: medicine_name, salt, quantity, expiry_date, purchase_price, selling_price, manufacturer
- `check_stock(medicine_name, quantity_needed)` compares available quantity against what is needed, not just whether any stock exists
- Expiry alerts for medicines expiring within 30 days
- Low-stock alerts for medicines below 10 units

**Endpoints:** `POST /api/inventory/add` · `GET /api/inventory/all` · `PUT /api/inventory/{id}` · `DELETE /api/inventory/{id}` · `GET /api/inventory/check`

---

### M3 — Wholesaler Mapping Engine

**What it does:** Maps medicine → manufacturer → wholesalers who stock that manufacturer.

**Implementation:**
- Two SQLite tables: `wholesalers` and `wholesaler_companies`
- `get_wholesalers_for_medicine(name)` chains M1 (get manufacturer) → query `wholesaler_companies`
- Built-in simulator endpoint for demos: `POST /api/simulator/wholesaler-reply`
- The simulator exposes `GET /api/simulator/order-request-id?session_id=xxx` so the React frontend can fetch the correct order request ID before posting a reply

**Seeded with:** Clean fictional regional wholesalers mapped to real manufacturer names from the dataset.

---

### M4 — Agentic AI Ordering System

**What it does:** The core autonomous agent. A LangGraph StateGraph that runs 6 nodes to negotiate and complete an order.

**Agent graph:**

```mermaid
flowchart TD
    A[check_stock_node] -->|"not in stock or insufficient quantity"| B[find_wholesalers_node]
    B -->|"wholesalers found"| C[send_requests_node]
    C --> D["wait_for_reply_node<br/>polls DB every 10 s, up to 10 min"]
    D -->|"reply received"| E["parse_reply_node<br/>Gemini Flash parses Hindi/Hinglish"]
    E --> F["flag_first_responder_node<br/>marks winner, cancels others"]
```

**Key implementation details:**
- Runs in a background thread, so the API returns the `session_id` immediately
- The `_sessions` dict is updated after every node, so the React frontend sees live progress
- The session is pre-registered before the thread starts, which eliminates race conditions
- Hindi/Hinglish reply parsing: `"haan bhai, 10 strip, 98 rupaye"` → `{available: true, quantity: 10, price: 98.0}`
- A rule-based fallback parser works without a Gemini API key

**Endpoints:** `POST /api/agent/order` · `GET /api/agent/status/{session_id}`

---

### M5 — Order Placer + PDF Generator

**What it does:** Confirms the winning wholesaler's order and generates a professional PDF purchase order.

**Implementation:**
- Reads the winner data M4 left in the DB
- Generates the PDF with ReportLab: shop header, FROM/TO addresses, itemised table, signature area, and PharmAI footer
- Shop details are configurable via `.env`
- PDFs are saved to `data/orders/order_{id}.pdf`
- *Mark Delivered* on the React frontend automatically adds the medicine to M2 inventory with a 25% selling-price markup

**Endpoints:** `POST /api/orders/confirm/{order_request_id}` · `GET /api/orders/download-pdf/{order_id}` · `GET /api/orders/all` · `PUT /api/orders/{id}/status`

---

### M6 — Prescription Reader

**What it does:** Reads a prescription image, extracts medicines with dosages, checks stock, and auto-triggers ordering for missing medicines.

**Pipeline:**
1. Tesseract OCR with image pre-processing (contrast boost, sharpening, resize to at least 1200px)
2. Tries Hindi+English OCR first, falls back to English-only if the Hindi pack is not installed
3. Gemini Flash extracts a structured medicine list from messy OCR text (handles abbreviations such as Tab, Cap, BD, TDS, OD, and 1-0-1 dosage patterns)
4. A rule-based fallback extractor works without Gemini
5. Each extracted medicine is checked against M2 `check_stock()`
6. `auto_order=true` triggers the M4 agent for each out-of-stock medicine
7. Similar medicine alternatives are shown automatically if no wholesaler stocks the requested brand

**Endpoint:** `POST /api/prescriptions/upload` (multipart form with image file)

---

### M7 — React Frontend Dashboard

**What it does:** A modern web dashboard for all 5 core workflows, with a responsive UI and full theme support.

| Page | Features |
|---|---|
| 🔍 Search Medicine | Searches inventory first, then ChromaDB. Automatic stock status on every result. |
| 📦 My Inventory | Add/edit/delete inline. Expiry colour coding. Low-stock indicators. |
| 🤖 Order Medicine | AI agent with live progress loader. Wholesaler reply simulator modal. PDF download. |
| 📋 Prescription | Image upload, in-stock/missing badges, per-medicine agent trackers, generic alternatives. |
| 📜 Order History | Mark Delivered (auto-adds to inventory). Edit/delete wholesalers inline. PDF downloads. |

**Theme and UI capabilities:**
- **Instant dark/light toggle** in the top navbar, next to the live Online/Offline indicator
- **Persistent preference** saved in `localStorage`, with a zero-flicker system-theme fallback
- **Stack:** React 18 + Vite + Tailwind CSS (`darkMode: 'class'`) + React Router + Axios + react-hot-toast + Lucide icons

---

### M8 — Notifications

**What it does:** Notifies the retailer when key events happen.

**Two modes, controlled by `USE_TWILIO` in `.env`:**
- `false` (default) — logs to `notifications.log` and the `notification_log` DB table
- `true` — sends real WhatsApp messages via the Twilio sandbox

**Triggers:**
- Wholesaler replied → called from M4 `flag_first_responder_node`
- Order confirmed → called from M5 `confirm_order`
- Expiry and low-stock alerts → called via `POST /api/notify/run-daily-check`

---

## Project Structure

```
RetailPharma-AI-Assistant/
├── app.py                     # Hugging Face Spaces entry point
├── packages.txt               # System packages for the Space (Tesseract)
├── requirements.txt
├── api/
│   └── main.py                # FastAPI app and all route registration
├── modules/
│   ├── m1_knowledge_base/     # Medicine knowledge base (ChromaDB)
│   ├── m2_inventory/          # Retailer inventory
│   ├── m3_wholesaler/         # Wholesaler mapping + simulator
│   ├── m4_agent/              # LangGraph ordering agent
│   ├── m5_order/              # Order placer + PDF generator
│   ├── m6_prescription/       # Prescription OCR
│   ├── m7_frontend/           # React + Vite + Tailwind dashboard
│   └── m8_notifications/      # Notifications
├── database/
│   ├── init_db.py
│   ├── seed_wholesalers.py
│   └── seed_inventory.py
├── scripts/
│   ├── clean_data.py
│   └── ingest_to_chromadb.py
└── data/
    ├── raw/                   # Kaggle CSV goes here
    ├── chroma_db/             # Persisted vector store
    └── orders/                # Generated purchase order PDFs
```

---

## Database Schema

SQLite database (`inventory.db`). Core tables and their relationships:

```mermaid
erDiagram
    WHOLESALERS ||--o{ WHOLESALER_COMPANIES : stocks
    WHOLESALERS ||--o{ ORDER_REQUESTS : receives
    ORDER_REQUESTS ||--o| ORDERS : "becomes"

    INVENTORY {
        int id PK
        string medicine_name
        string salt
        int quantity
        date expiry_date
        float purchase_price
        float selling_price
        string manufacturer
    }
    WHOLESALERS {
        int id PK
        string name
    }
    WHOLESALER_COMPANIES {
        int wholesaler_id FK
        string manufacturer
    }
    ORDER_REQUESTS {
        int id PK
        string session_id
        int wholesaler_id FK
    }
    ORDERS {
        int id PK
        int order_request_id FK
        string status
    }
```

Other tables: `prescriptions` and `notification_log`.

---

## Design Decisions

| Choice | Why |
|---|---|
| **LangGraph** for the agent | The ordering flow is a state machine with branching and waiting. LangGraph makes each step explicit, inspectable, and easy to extend. |
| **ChromaDB** for search | Brand names are often misspelled or partial. Semantic embeddings handle `dolo` → Dolo 650 where SQL `LIKE` would fail. |
| **all-MiniLM-L6-v2** | Small, runs on CPU, free. Good enough for 11k medicines and fast on a free Space. |
| **SQLite** | Zero setup, a single file, ideal for a single-shop deployment and for demos. |
| **Gemini Flash + rule-based fallback** | Free-tier LLM for messy Hinglish. The fallback keeps the app working if the key is missing or rate-limited. |
| **Background thread + polling** | The API returns a `session_id` instantly and the UI polls progress, so long waits for wholesaler replies never block requests. |
| **Inventory-first search** | A pharmacist wants to know "do I already have it?" before looking at the global catalogue. |

---

## Running Locally

### Prerequisites

- Python 3.10 or higher
- Node.js LTS — https://nodejs.org
- Tesseract OCR — https://github.com/UB-Mannheim/tesseract/wiki
  - Install to `C:\Program Files\Tesseract-OCR\` (Windows)
- Gemini API key — https://aistudio.google.com (free)
- Kaggle medicine dataset — https://www.kaggle.com/datasets/singhnavjot2062001/11000-medicine-details

### Setup (one time)

**Step 1 — Clone the project**
```bash
git clone https://github.com/ShreyanshDangi/RetailPharma-AI-Assistant.git
cd RetailPharma-AI-Assistant
```

**Step 2 — Create a virtual environment and install dependencies**
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip install exceptiongroup
```

**Step 3 — Configure the environment**

Create a `.env` file in the project root (see [Environment Variables](#environment-variables)):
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

**Step 5 — Set up the database**
```bash
python database/init_db.py
python database/seed_wholesalers.py
python database/seed_inventory.py
```

**Step 6 — Build the ChromaDB knowledge base**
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

### Running (every time)

You need **two terminals open at the same time**.

**Terminal 1 — FastAPI backend**
```bash
venv\Scripts\activate
uvicorn api.main:app --reload --port 8000
```

**Terminal 2 — React frontend**
```bash
cd modules\m7_frontend
npm run dev
```

- React dashboard: `http://localhost:5173`
- Swagger API docs: `http://localhost:8000/docs`

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GEMINI_API_KEY` | Optional | — | Enables Gemini parsing. Without it, rule-based fallback parsers are used. |
| `DATABASE_PATH` | Yes | `database/inventory.db` | Path to the SQLite database file. |
| `CHROMA_PATH` | Yes | `data/chroma_db` | Folder where the ChromaDB vector store is persisted. |
| `SHOP_NAME` | Yes | — | Shop name printed on purchase order PDFs. |
| `SHOP_ADDRESS` | Yes | — | Shop address printed on PDFs. |
| `SHOP_PHONE` | Yes | — | Shop phone printed on PDFs. |
| `SHOP_LICENSE_NO` | Yes | — | Drug licence number printed on PDFs. |
| `USE_TWILIO` | No | `false` | `true` sends real WhatsApp messages, `false` logs notifications only. |
| `VITE_API_URL` | Frontend (Vercel) | `http://localhost:8000` | Backend URL the React app calls. |

If `USE_TWILIO=true`, add your Twilio credentials as well (account SID, auth token, WhatsApp sender and recipient numbers).

---

## Complete End-to-End Test

To verify every module is working:

1. **Search:** Go to `http://localhost:5173` → type `dolo` → Dolo 650 shows `✅ In stock — 50 units`.
2. **Order:** Go to Order Medicine → type `Ofloxacin`, quantity `10` → Find Wholesalers → matched suppliers appear.
3. **AI ordering:** Click *Start AI Ordering* → wait for the loader → click *Reply as Wholesaler* → enter price ₹85 → Send Reply.
4. **Confirmation:** Within 10 seconds: 🎯 Reply Received → Confirm Order & Generate PDF → the PDF downloads with the shop header.
5. **Inventory update:** Go to Order History → click *Mark Delivered* → Ofloxacin is added to inventory automatically.
6. **Prescription OCR:** Go to Prescription → upload an image → medicines are extracted → in-stock shown in green, missing shown in red.
7. **Theme toggle:** Click the Sun / Moon icon in the top navbar → it switches between Dark and Light modes.

---

## Testing

- **Manual:** the end-to-end checklist above covers all 8 modules.
- **Interactive API testing:** every endpoint can be tried from Swagger at `/docs`.
- **Planned automated tests:** `pytest` unit tests for `check_stock`, the Hinglish reply parser (including the rule-based fallback), and the PDF generator, plus API tests with FastAPI's `TestClient`.

---

## API Reference

Full interactive documentation is available at **`/docs`**.

| Method | Endpoint | Module | Description |
|---|---|---|---|
| `GET` | `/api/medicines/search?q=paracetamol` | M1 | Semantic medicine search |
| `GET` | `/api/inventory/all` | M2 | List all stock |
| `GET` | `/api/inventory/check?name=Dolo` | M2 | Check if a medicine is in stock |
| `POST` | `/api/inventory/add` | M2 | Add a medicine to stock |
| `GET` | `/api/wholesalers/for-medicine?name=Azithral` | M3 | Find wholesalers for a medicine |
| `POST` | `/api/simulator/wholesaler-reply` | M3 | Simulate a wholesaler reply |
| `GET` | `/api/simulator/order-request-id?session_id=xxx` | M3 | Get the order request ID for a session |
| `POST` | `/api/agent/order` | M4 | Start the AI ordering agent |
| `GET` | `/api/agent/status/{session_id}` | M4 | Poll agent status |
| `POST` | `/api/orders/confirm/{order_request_id}` | M5 | Confirm order + generate PDF |
| `GET` | `/api/orders/download-pdf/{order_id}` | M5 | Download PDF |
| `PUT` | `/api/orders/{id}/status` | M5 | Update order status (delivered) |
| `POST` | `/api/prescriptions/upload` | M6 | Upload and process a prescription |
| `PUT` | `/api/wholesalers/update/{id}` | M3 | Edit wholesaler details |
| `POST` | `/api/notify/test` | M8 | Send a test notification |
| `POST` | `/api/notify/run-daily-check` | M8 | Trigger expiry + low-stock alerts |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `pytesseract.TesseractNotFoundError` | Install Tesseract and make sure it is at `C:\Program Files\Tesseract-OCR\` or on your `PATH`. |
| Hindi OCR not working | Install the Hindi language pack (`hin.traineddata`). The app falls back to English-only automatically. |
| `ModuleNotFoundError: exceptiongroup` | Run `pip install exceptiongroup` (included in the setup steps). |
| Search returns nothing / ChromaDB empty | Run `scripts/clean_data.py` and `scripts/ingest_to_chromadb.py`. The first ingestion takes about 4 minutes. |
| Agent shows 404 "session starting" | Make sure you are on the latest version. Session IDs are now pre-registered before the thread starts. |
| Gemini errors or rate limits | The free tier has quotas. The rule-based fallback parser keeps the app working. |
| Frontend shows "Offline" | Check that the backend is running on port 8000, or that `VITE_API_URL` points to your deployed backend. |
| CORS errors in the browser | Confirm the backend allows your frontend origin (CORS is enabled by default in `api/main.py`). |

---

## Limitations and Future Work

**Current limitations**
- Wholesalers are **simulated** — replies come from the built-in simulator, not from real conversations
- Gemini free-tier quotas can slow parsing; the fallback parser is less accurate on complex replies
- Tesseract struggles with **handwritten** prescriptions
- No user authentication or multi-shop support yet
- SQLite is great for a single shop but not for heavy concurrent use

**Roadmap (Stage 2)**
- [ ] Drug-drug interaction safety warnings (local SQLite clinical database)
- [ ] POS counter billing with WhatsApp / Email receipt dispatch
- [ ] Business analytics dashboard — sales vs. purchases and profit margins
- [ ] Real two-way WhatsApp conversations with wholesalers
- [ ] Authentication and role-based access
- [ ] Multi-shop / multi-user support with PostgreSQL
- [ ] Price comparison across wholesalers instead of first-responder-wins
- [ ] Automated test suite and CI (GitHub Actions)

---

## Development Journey

<details>
<summary><b>Issues identified and solved during development (click to expand)</b></summary>

<br>

### Phase 1 — Streamlit Prototype to React Migration
- Streamlit reruns on button clicks caused navigation and state resets.
- Rebuilt from scratch with React 18 + Vite + Tailwind CSS for independent tab navigation and parallel stock queries.

### Phase 2 — Agent Race Conditions and Polling
- Fixed a race condition where frontend polling returned 404 "session starting" by pre-registering session IDs in memory before the agent thread starts.
- The simulator modal now fetches the accurate `order_request_id` directly before dispatching replies.

### Phase 3 — Inventory and Search Accuracy
- **Priority search:** local inventory is searched first, ChromaDB second. Inventory matches appear at the top with a `📦 Your Inventory` badge.
- **Stock threshold logic:** `check_stock_node` compares `quantity >= quantity_needed` instead of simply checking whether stock is greater than 0.

### Phase 4 — Dark Mode and Visual Redesign
- Configured Tailwind CSS `darkMode: 'class'` across the entire component tree.
- Adapted cards, text, inputs, dropdowns, badges, and modals for both dark charcoal (`slate-900`/`slate-950`) and crisp light themes.
- Added a smooth theme toggle button next to the Online/Offline status indicator in the top navbar.

### Phase 5 — Cloud Deployment and Data Privacy
- **FastAPI backend on Hugging Face Spaces:** configured via the Gradio SDK (`app.py`), Tesseract dependencies in `packages.txt`, and ZeroGPU compatibility.
- **Frontend on Vercel:** dynamic `VITE_API_URL` environment binding and client-side routing rewrites (`vercel.json`).
- **Privacy and safety:** sanitized all dummy seed data into fictional demo representations (`Fictional MediCare Pharmacy`, fictional addresses and phone numbers) so the project is safe as an open-source portfolio piece.

</details>

---

## Contributing

Contributions, issues, and feature ideas are welcome.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## Disclaimer

PharmAI is a **demonstration and portfolio project**. All shops, wholesalers, addresses, phone numbers, and licence numbers are fictional. It is **not** a medical, clinical, or regulatory tool and must not be used to make medical decisions or as a substitute for a licensed pharmacist's judgement.

---

## Acknowledgements

- [Kaggle — 11,000 Medicine Details](https://www.kaggle.com/datasets/singhnavjot2062001/11000-medicine-details) — medicine dataset
- [HuggingFace — sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) — free CPU embedding model
- [LangChain / LangGraph](https://langchain-ai.github.io/langgraph) — agent orchestration framework
- [Google Gemini API](https://aistudio.google.com) — free LLM API for Hindi/Hinglish reply parsing
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) — open-source OCR engine
- [ChromaDB](https://chromadb.com) — vector database for semantic search
- [ReportLab](https://reportlab.com) — PDF generation engine

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

## Author

<div align="center">

**Shreyansh Dangi**

[GitHub](https://github.com/ShreyanshDangi) · [LinkedIn](https://www.linkedin.com/in/shreyanshdangi/) · [Email](mailto:shreyanshdangi464@gmail.com)

⭐ If you found this project useful, consider giving it a star!

</div>
