"""PCI DataFlow API — FastAPI application.

Builds the full PCI model once at startup, then serves fast read endpoints
for the React frontend.  Also serves the built frontend in production.
"""
from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import FRONTEND_DIST
from .schemas import SimulateRequest
from .state import AppState

STATE: AppState | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global STATE
    if STATE is None:                       # may be pre-seeded by tests
        t = time.time()
        print("[PCI DataFlow] building model from data/ ...")
        STATE = AppState()
        print(f"[PCI DataFlow] model ready in {time.time() - t:.1f}s "
              f"({STATE.pg.G.number_of_nodes()} systems, "
              f"{STATE.pg.G.number_of_edges()} dependencies)")
    yield


app = FastAPI(
    title="PCI DataFlow API",
    description="Explainable PCI cardholder-data lineage, risk and "
                "tokenization decision support.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _state() -> AppState:
    if STATE is None:                       # pragma: no cover
        raise HTTPException(503, "model still loading")
    return STATE


# --------------------------------------------------------------------------
# API routes
# --------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return {"status": "ok", "model_loaded": STATE is not None}


@app.get("/api/overview")
def overview():
    return _state().overview()


@app.get("/api/graph")
def graph(mode: str = Query("top"), focus: str | None = None,
          limit: int = Query(140, ge=10, le=400)):
    return _state().graph(mode=mode, focus=focus, limit=limit)


@app.get("/api/nodes/{node_id}")
def node(node_id: str):
    result = _state().node(node_id)
    if "error" in result:
        raise HTTPException(404, result["error"])
    return result


@app.get("/api/search")
def search(q: str = Query(""), limit: int = Query(20, ge=1, le=100)):
    return {"query": q, "results": _state().search(q, limit)}


@app.get("/api/heavy-hitters")
def heavy_hitters(by: str = Query("influence"), limit: int = Query(25, ge=1, le=100)):
    return _state().heavy_hitters(by=by, limit=limit)


@app.get("/api/risk")
def risk():
    return _state().risk_summary()


@app.post("/api/simulate")
def simulate(req: SimulateRequest):
    return _state().simulate(req.tokenized)


@app.get("/api/dag")
def dag():
    return _state().dag_info()


@app.get("/api/leakage")
def leakage():
    return _state().leakage()


@app.get("/api/signals")
def signals():
    return _state().signals()


@app.get("/api/lineage")
def lineage(source: str, target: str):
    return _state().lineage(source, target)


@app.get("/api/report")
def report():
    return _state().report()


# --------------------------------------------------------------------------
# Serve the built frontend (production).  In dev the frontend runs on Vite.
# --------------------------------------------------------------------------
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True),
              name="frontend")
