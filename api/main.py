"""
api/main.py — PharmAI FastAPI Application (COMPLETE — all 8 modules)

Run with:
    cd pharma-retailer-ai
    uvicorn api.main:app --reload --port 8000

Docs: http://localhost:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import medicines        # M1
from api.routers import inventory        # M2
from api.routers import wholesalers      # M3
from api.routers import simulator        # M3
from api.routers import agent            # M4
from api.routers import orders           # M5
from api.routers import prescriptions    # M6
from api.routers import notifications    # M8

app = FastAPI(
    title       = "PharmAI -- Medicine Retailer System",
    description = "AI-powered medicine ordering system for retail pharmacies",
    version     = "1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(medicines.router)
app.include_router(inventory.router)
app.include_router(wholesalers.router)
app.include_router(simulator.router)
app.include_router(agent.router)
app.include_router(orders.router)
app.include_router(prescriptions.router)
app.include_router(notifications.router)

@app.get("/", tags=["Health"])
def root():
    return {
        "status":  "running",
        "message": "PharmAI API is live — all 8 modules active",
        "docs":    "http://localhost:8000/docs",
        "modules": ["M1 medicines", "M2 inventory", "M3 wholesalers",
                    "M4 agent", "M5 orders", "M6 prescriptions", "M8 notifications"]
    }

@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
