"""
FastAPI Application Entrypoint
===============================
Initializes the FastAPI app with CORS middleware, static dashboard mounting, and routes.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.api.crucible_routes import router as crucible_router
from src.api.routes import router
from src.db.session import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

STATIC_DIR = Path(__file__).resolve().parent.parent.parent / "static"
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        init_db()
    except Exception:
        logging.getLogger(__name__).warning("Database init skipped or failed", exc_info=True)
    yield


app = FastAPI(
    title="WealthCrucible Institutional Engine API",
    description="Deterministic Quantitative Modeling & Autonomous Multi-Agent Red Teaming for Indian Equities",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static folder for CSS, JS, and JSON assets
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(router)
app.include_router(crucible_router)


@app.get("/")
def get_dashboard():
    """Serve the interactive client meeting dashboard."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file, headers={"Cache-Control": "no-store, max-age=0"})
    return {
        "engine": "WealthCrucible",
        "documentation": "/docs",
        "health": "/api/v1/health",
    }


@app.get("/dashboard")
def get_dashboard_alias():
    return get_dashboard()


@app.get("/sample-portfolio")
def get_sample_portfolio_published():
    """Serve published model portfolio baseline JSON."""
    json_file = DATA_DIR / "sample_portfolio_published.json"
    if json_file.exists():
        return FileResponse(json_file, media_type="application/json")
    return {"error": "Sample portfolio not found"}
