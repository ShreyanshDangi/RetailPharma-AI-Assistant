# PharmAI — How to Run

## Prerequisites
- Python 3.10+ installed
- Node.js (LTS) installed — https://nodejs.org
- Tesseract OCR installed — https://github.com/UB-Mannheim/tesseract/wiki

---

## First Time Setup (do this only once)

### 1. Install Python dependencies
```bash
cd pharma-retailer-ai
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip install exceptiongroup
```

### 2. Setup the database
```bash
python database/init_db.py
python database/seed_wholesalers.py
python database/seed_inventory.py
```

### 3. Setup ChromaDB (medicine knowledge base)
```bash
python scripts/clean_data.py
python scripts/ingest_to_chromadb.py
```

### 4. Install React dependencies
```bash
cd modules\m7_frontend
npm install
cd ..\..
```

---

## Running the Project (every time)

You need **2 terminals open at the same time**.

---

### Terminal 1 — FastAPI Backend

```bash
cd pharma-retailer-ai
venv\Scripts\activate
pip install exceptiongroup
uvicorn api.main:app --reload --port 8000
```

Wait until you see:
```
INFO:     Application startup complete.
```

---

### Terminal 2 — React Frontend

```bash
cd pharma-retailer-ai
cd modules\m7_frontend
npm run dev
```

Wait until you see:
```
VITE ready in Xms
➜  Local:   http://localhost:5173/
```

---

## Open in Browser

```
http://localhost:5173
```

---

## API Docs (Swagger)

```
http://localhost:8000/docs
```

---

## Project Structure

```
pharma-retailer-ai/
├── api/                    ← FastAPI backend (all endpoints)
├── modules/
│   ├── m1_knowledge_base/  ← ChromaDB medicine search
│   ├── m2_inventory/       ← Inventory management
│   ├── m3_wholesaler/      ← Wholesaler mapping
│   ├── m4_agent/           ← LangGraph AI ordering agent
│   ├── m5_order/           ← Order placement + PDF generation
│   ├── m6_prescription/    ← OCR prescription reader
│   ├── m7_frontend/        ← React frontend (this folder)
│   └── m8_notifications/   ← WhatsApp notifications
├── database/               ← SQLite DB + seed scripts
├── data/                   ← ChromaDB + medicine CSV
└── .env                    ← API keys and config
```

---

## Environment Variables (.env)

```
GEMINI_API_KEY=your_key_here
DATABASE_PATH=database/inventory.db
CHROMA_PATH=data/chroma_db
SHOP_NAME=Fictional MediCare Pharmacy
SHOP_ADDRESS=Plot 42, Sector 9, Fictional Zone, New Delhi 110099
SHOP_PHONE=+91 99999 00000
SHOP_LICENSE_NO=DL-DEMO-2026-99999
USE_TWILIO=false
```

---

## Common Errors

| Error | Fix |
|---|---|
| `No module named 'exceptiongroup'` | Run `pip install exceptiongroup` |
| `No module named 'api'` | Make sure you are inside `pharma-retailer-ai/` folder |
| `API server: offline` in browser | Terminal 1 is not running — start uvicorn |
| `npm run dev` fails | Run `npm install` first inside `modules/m7_frontend/` |
| Tesseract not found | Install from https://github.com/UB-Mannheim/tesseract/wiki |
| ChromaDB empty | Run `python scripts/ingest_to_chromadb.py` |
