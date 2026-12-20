"""
FastAPI Application Entrypoint
===============================
Initializes the FastAPI app with CORS middleware, static dashboard mounting, and routes.
"""

from __future__ import annotations

import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError, DisconnectionError, TimeoutError as SQLTimeoutError, DBAPIError

from src.api.baskets_routes import router as baskets_router
from src.api.billing_routes import router as billing_router
from src.api.compliance_routes import router as compliance_router
from src.api.execution_webhooks import router as execution_webhooks_router
from src.api.crucible_routes import router as crucible_router
from src.api.ops_auth import resolve_ops_staff
from src.api.ops_oidc import router as ops_oidc_router
from src.api.ops_routes import router as ops_router
from src.api.ops_work_routes import router as ops_work_router
from src.api.personalization_routes import router as personalization_router
from src.api.pipeline_routes import router as pipeline_router
from src.api.rate_limit import RateLimitAndSecurityMiddleware
from src.api.retention_routes import router as retention_router
from src.api.furnace_routes import furnace_router
from src.api.routes import HealthResponse, router
from src.api.sikka_v1_routes import router as sikka_v1_router
from src.api.three_baskets_routes import router as three_baskets_router
from src.api.waitlist_routes import router as waitlist_router
from src.api.webhooks import router as webhooks_router
from src.portfolio.portfolio_builder import create_portfolio_build_router
from src.portfolio.rebalancer_engine import create_rebalancer_router
from src.config import get_settings
from src.db.session import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

STATIC_DIR = Path(__file__).resolve().parent.parent.parent / "static"
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

# ── CORS ───────────────────────────────────────────────────────────────────
DEFAULT_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8081",
    "https://main.d64lq2xspxouy.amplifyapp.com",
    "https://main.dub3orthtsmmk.amplifyapp.com",
    "https://sikkawealth.com",
    "https://www.sikkawealth.com",
]


def resolve_allowed_origins() -> list[str]:
    """
    Resolve the CORS allow-list.

    Order of precedence:
      1. ``ALLOWED_ORIGINS`` env var (comma separated), e.g.
         ``ALLOWED_ORIGINS=https://sikkawealth.com,https://app.sikkawealth.com``
      2. Sensible defaults (local dev + production domains).
    The legacy ``CORS_ALLOWED_ORIGINS`` setting is merged in when present.
    """
    raw = os.getenv("ALLOWED_ORIGINS", "")
    origins = [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
    if not origins:
        env_name = (os.getenv("ENVIRONMENT") or os.getenv("ENV") or "").lower()
        if env_name == "production":
            origins = ["https://sikkawealth.com", "https://www.sikkawealth.com"]
        else:
            origins = list(DEFAULT_ALLOWED_ORIGINS)
    for origin in get_settings().cors_allowed_origins:
        cleaned = origin.strip().rstrip("/")
        if cleaned and cleaned not in origins:
            origins.append(cleaned)
    return origins


# ── Health ─────────────────────────────────────────────────────────────────
BASKET_PERFORMANCE_DIR = Path(__file__).resolve().parents[2] / "data" / "output" / "basket_performance"
BASKET_PERFORMANCE_FILES = (
    "aggressive_performance.json",
    "balanced_performance.json",
    "conservative_performance.json",
)

# Daily refresh status log
DAILY_REFRESH_STATUS_LOG = Path(__file__).resolve().parents[2] / "logs" / "daily_refresh" / "status.jsonl"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        init_db()
    except Exception:
        logging.getLogger(__name__).warning("Database init skipped or failed", exc_info=True)
    try:
        from src.three_baskets.ingestion.scheduler import start_market_data_scheduler

        start_market_data_scheduler()
    except Exception:
        logging.getLogger(__name__).warning("Market data scheduler startup skipped", exc_info=True)
    yield
    try:
        from src.three_baskets.ingestion.scheduler import stop_market_data_scheduler

        stop_market_data_scheduler()
    except Exception:
        pass


app = FastAPI(
    title="WealthCrucible Institutional Engine API",
    description="Deterministic Quantitative Modeling & Autonomous Multi-Agent Red Teaming for Indian Equities",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(RateLimitAndSecurityMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=resolve_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MOCKUPS_DIR = Path(__file__).resolve().parents[2] / "mockups"
MOBILE_DIST_DIR = Path(__file__).resolve().parents[2] / "mobile" / "dist-web"
WEB_OUT_DIR = Path(__file__).resolve().parents[2] / "web" / "out"


class PublicStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        if Path(path).name == "ops_console.html":
            return Response(status_code=404)
        return await super().get_response(path, scope)


# Mount static folder for CSS, JS, and JSON assets
if STATIC_DIR.exists():
    app.mount("/static", PublicStaticFiles(directory=str(STATIC_DIR)), name="static")

if MOCKUPS_DIR.exists():
    app.mount("/mockups", StaticFiles(directory=str(MOCKUPS_DIR)), name="mockups")

if (WEB_OUT_DIR / "_next").exists():
    app.mount("/_next", StaticFiles(directory=str(WEB_OUT_DIR / "_next")), name="next_assets")

WEB_MODELS_DIR = WEB_OUT_DIR / "models"
WEB_MODELS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/models", StaticFiles(directory=str(WEB_MODELS_DIR)), name="next_models")

if (MOBILE_DIST_DIR / "_expo").exists():
    app.mount("/_expo", StaticFiles(directory=str(MOBILE_DIST_DIR / "_expo")), name="expo")

if (MOBILE_DIST_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(MOBILE_DIST_DIR / "assets")), name="mobile_assets")

@app.api_route("/favicon.ico", methods=["GET", "HEAD"])
def get_favicon():
    fav = MOBILE_DIST_DIR / "favicon.ico"
    if fav.exists():
        return FileResponse(fav)
    svg_fav = STATIC_DIR / "favicon.svg"
    if svg_fav.exists():
        return FileResponse(svg_fav, media_type="image/svg+xml")
    raise HTTPException(status_code=404, detail="Favicon not found")

# ── DB Connection Exception Handler ─────────────────────────────────────────
@app.exception_handler(OperationalError)
@app.exception_handler(DisconnectionError)
@app.exception_handler(SQLTimeoutError)
@app.exception_handler(DBAPIError)
async def db_connection_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Handle database connection/timeout errors with 503 Service Unavailable.
    Returns a consistent error response without exposing internal details.
    """
    # Only handle actual connection/timeout errors, not other DBAPI errors
    if isinstance(exc, DBAPIError) and not isinstance(exc, (OperationalError, DisconnectionError, SQLTimeoutError)):
        raise exc
    
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "detail": "Database temporarily unreachable",
            "code": "DB_UNAVAILABLE",
        },
    )


app.include_router(router)
app.include_router(baskets_router)
app.include_router(crucible_router)
app.include_router(sikka_v1_router)
app.include_router(three_baskets_router)
app.include_router(personalization_router)
app.include_router(compliance_router)
app.include_router(retention_router)
app.include_router(execution_webhooks_router)
app.include_router(billing_router)
app.include_router(pipeline_router)
app.include_router(webhooks_router)
app.include_router(waitlist_router)
app.include_router(ops_router)
app.include_router(ops_work_router)
app.include_router(ops_oidc_router)
app.include_router(create_portfolio_build_router())
app.include_router(create_rebalancer_router())
app.include_router(furnace_router)


@app.get("/health")
@app.get("/api/health")
@app.get("/api/v1/health")
def get_health() -> dict[str, Any]:
    """
    Lightweight deployment health probe.

    Reports whether the three pre-generated basket performance reports are
    present on disk, so the frontend can rely on the performance endpoints.
    """
    baskets_ready = all(
        (BASKET_PERFORMANCE_DIR / filename).exists()
        for filename in BASKET_PERFORMANCE_FILES
    )
    return {
        "status": "ok",
        "baskets_ready": baskets_ready,
    }


@app.get("/api/v1/health/details")
def get_health_details() -> HealthResponse:
    """Service health and LLM routing configuration."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        service="WealthCrucible Institutional Quant & Agent Engine",
        primary_model=settings.llm_primary_model,
        secondary_model=settings.llm_secondary_model,
        triage_model=settings.llm_triage_model,
        zero_math_invariant=True,
    )


@app.get("/api/v1/ops/refresh-status")
def get_refresh_status() -> dict[str, Any]:
    """
    Lightweight endpoint returning the latest daily refresh status.
    Reads the last line from logs/daily_refresh/status.jsonl.
    """
    if not DAILY_REFRESH_STATUS_LOG.exists():
        return {
            "status": "no_log",
            "message": "Daily refresh status log not found",
            "last_run": None,
            "stage": None,
            "details": None,
        }
    
    try:
        with open(DAILY_REFRESH_STATUS_LOG, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        if not lines:
            return {
                "status": "empty_log",
                "message": "Status log exists but is empty",
                "last_run": None,
                "stage": None,
                "details": None,
            }
        
        # Get the last non-empty line
        last_line = None
        for line in reversed(lines):
            line = line.strip()
            if line:
                last_line = line
                break
        
        if not last_line:
            return {
                "status": "empty_log",
                "message": "Status log exists but contains no valid entries",
                "last_run": None,
                "stage": None,
                "details": None,
            }
        
        import json
        entry = json.loads(last_line)
        
        return {
            "status": "ok",
            "last_run": entry.get("timestamp") or entry.get("ts") or entry.get("time"),
            "stage": entry.get("stage") or entry.get("step"),
            "details": entry.get("details") or entry.get("message") or entry.get("data"),
            "raw": entry,
        }
    except json.JSONDecodeError:
        return {
            "status": "parse_error",
            "message": "Failed to parse last log entry as JSON",
            "last_run": None,
            "stage": None,
            "details": None,
        }
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Failed to read refresh status: {exc}",
            "last_run": None,
            "stage": None,
            "details": None,
        }


@app.get("/")
def get_dashboard():
    """Serve the SikkaWealth Next.js static export, falling back to legacy static/index.html."""
    web_index = WEB_OUT_DIR / "index.html"
    if web_index.exists():
        return FileResponse(web_index, headers={"Cache-Control": "no-store, max-age=0"})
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


@app.api_route("/app", methods=["GET", "HEAD"])
def get_web_app():
    """Serve the Next.js /app dashboard if built, falling back to mobile bundle."""
    web_app_index = WEB_OUT_DIR / "app" / "index.html"
    if web_app_index.exists():
        return FileResponse(web_app_index, headers={"Cache-Control": "no-store, max-age=0"})
    return get_mobile_app()


@app.api_route("/mobile", methods=["GET", "HEAD"])
def get_mobile_app():
    """Serve the real compiled React Native / Expo web client."""
    index_file = MOBILE_DIST_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file, headers={"Cache-Control": "no-store, max-age=0"})
    raise HTTPException(status_code=404, detail="Mobile web bundle not found")


@app.get("/ops")
@app.get("/console")
def get_ops_console(request: Request):
    """Serve the company-level Institutional Operations & Quant Console."""
    settings = get_settings()
    ops_file = STATIC_DIR / "ops_console.html"
    if resolve_ops_staff(request) is not None and ops_file.exists():
        return FileResponse(ops_file, headers={"Cache-Control": "no-store, max-age=0"})
    login_file = STATIC_DIR / "ops_login.html"
    if login_file.exists():
        login_html = login_file.read_text(encoding="utf-8").replace(
            "__GOOGLE_OIDC_CLIENT_ID__", json.dumps(settings.google_oidc_client_id)
        ).replace(
            "__OPS_ALLOWED_EMAIL_DOMAIN__", json.dumps(settings.ops_allowed_email_domain)
        )
        return HTMLResponse(login_html, headers={"Cache-Control": "no-store, max-age=0"})
    raise HTTPException(status_code=404, detail="Ops console not found")


@app.api_route("/preview", methods=["GET", "HEAD"])
@app.api_route("/mockups-preview", methods=["GET", "HEAD"])
def redirect_preview_to_ops():
    """Gracefully redirect legacy mockup preview requests to the Operations Console."""
    return RedirectResponse(url="/ops", status_code=302)


@app.get("/equity")
@app.get("/equity-model")
@app.get("/cap-table")
def get_equity_calculator():
    """Serve the interactive Founders Equity & Sweat Ledger Simulator."""
    f = STATIC_DIR / "equity_calculator.html"
    if f.exists():
        return FileResponse(f, headers={"Cache-Control": "no-store, max-age=0"})
    raise HTTPException(status_code=404, detail="Equity calculator not found")


@app.get("/partnership-model")
@app.get("/sovereign-model")
@app.get("/term-sheet-viewer")
def get_partnership_model():
    """Serve the interactive Sovereign Cap Table & Dynamic Partnership Simulator."""
    f = STATIC_DIR / "partnership_model.html"
    if f.exists():
        return FileResponse(f, headers={"Cache-Control": "no-store, max-age=0"})
    raise HTTPException(status_code=404, detail="Partnership model simulator not found")


@app.get("/term-sheet")
@app.get("/founder-term-sheet")
@app.get("/download/term-sheet")
def get_founder_term_sheet_pdf():
    """Serve the official Founder Sovereign Cap Table & Milestone Term Sheet PDF."""
    pdf_path = STATIC_DIR / "Crucible_Technologies_Founder_Sovereign_Cap_Table_Term_Sheet.pdf"
    if pdf_path.exists():
        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            filename="Crucible_Technologies_Founder_Sovereign_Cap_Table_Term_Sheet.pdf"
        )
    raise HTTPException(status_code=404, detail="Term sheet PDF not found")



@app.get("/spreadsheets")
@app.get("/spreadsheet")
@app.get("/mf-suite")
def get_spreadsheet_viewer():
    """Serve the interactive Mutual Fund Database & Anomaly Reconciler Viewer."""
    f = STATIC_DIR / "spreadsheet_viewer.html"
    if f.exists():
        return FileResponse(f, headers={"Cache-Control": "no-store, max-age=0"})
    f_data = DATA_DIR / "spreadsheet_viewer.html"
    if f_data.exists():
        return FileResponse(f_data, headers={"Cache-Control": "no-store, max-age=0"})
    raise HTTPException(status_code=404, detail="Spreadsheet viewer not found")




@app.get("/download/mf-suite-excel")
def download_mf_suite_excel():
    excel_file = DATA_DIR / "MUTUAL_FUND_MASTER_SUITE.xlsx"
    if excel_file.exists():
        return FileResponse(
            excel_file,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename="MUTUAL_FUND_MASTER_SUITE.xlsx",
        )
    raise HTTPException(status_code=404, detail="Excel file not found")


@app.get("/download/mf-db-csv")
def download_mf_db_csv():
    csv_file = DATA_DIR / "MUTUAL_FUND_DATABASE_MASTER.csv"
    if csv_file.exists():
        return FileResponse(csv_file, media_type="text/csv", filename="MUTUAL_FUND_DATABASE_MASTER.csv")
    raise HTTPException(status_code=404, detail="CSV file not found")


@app.get("/download/mf-audit-csv")
def download_mf_audit_csv():
    csv_file = DATA_DIR / "MF_RECONCILER_ANOMALY_AUDIT.csv"
    if csv_file.exists():
        return FileResponse(csv_file, media_type="text/csv", filename="MF_RECONCILER_ANOMALY_AUDIT.csv")
    raise HTTPException(status_code=404, detail="CSV file not found")


@app.get("/sample-portfolio")
def get_sample_portfolio_published():
    """Serve published model portfolio baseline JSON."""
    json_file = DATA_DIR / "sample_portfolio_published.json"
    if json_file.exists():
        return FileResponse(json_file, media_type="application/json")
@app.get("/favicon.ico")
def get_favicon():
    fav_file = STATIC_DIR / "images" / "crucible_mark_dark.svg"
    if fav_file.exists():
        return FileResponse(fav_file, media_type="image/svg+xml")
    raise HTTPException(status_code=404, detail="Favicon not found")


_NO_STORE = {"Cache-Control": "no-store, max-age=0"}
_LEGAL_PAGES = {
    "about": "about.html",
    "terms": "terms.html",
    "privacy": "privacy.html",
    "cookies": "cookies.html",
    "security": "security.html",
    "refunds": "refunds.html",
    "compliance": "compliance.html",
    "support": "support.html",
    "status": "status.html",
}


def _html_page(filename: str) -> FileResponse:
    path = STATIC_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Page not found")
    return FileResponse(path, headers=_NO_STORE)


@app.get("/about")
def get_about_page():
    return _html_page(_LEGAL_PAGES["about"])


@app.get("/terms")
def get_terms_page():
    return _html_page(_LEGAL_PAGES["terms"])


@app.get("/privacy")
def get_privacy_page():
    return _html_page(_LEGAL_PAGES["privacy"])


@app.get("/cookies")
def get_cookies_page():
    return _html_page(_LEGAL_PAGES["cookies"])


@app.get("/security")
def get_security_page():
    return _html_page(_LEGAL_PAGES["security"])


@app.get("/refunds")
def get_refunds_page():
    return _html_page(_LEGAL_PAGES["refunds"])


@app.get("/compliance")
def get_compliance_page():
    return _html_page(_LEGAL_PAGES["compliance"])


@app.get("/support")
def get_support_page():
    return _html_page(_LEGAL_PAGES["support"])


@app.get("/status")
def get_status_page():
    return _html_page(_LEGAL_PAGES["status"])


@app.get("/calculators")
def get_calculators_page():
    return _html_page("calculators.html")


@app.get("/advisor")
@app.get("/adviser")
def get_advisor_desk():
    return _html_page("advisor.html")


@app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
def serve_nextjs_static_export(full_path: str):
    """Serve Next.js static export routes/assets from web/out (e.g., /baskets, /personalize, /ops/baskets)."""
    clean_path = full_path.strip("/")
    if not clean_path or clean_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")

    if not WEB_OUT_DIR.exists():
        raise HTTPException(status_code=404, detail="Not Found")

    base = WEB_OUT_DIR.resolve()
    candidates = [
        WEB_OUT_DIR / clean_path,
        WEB_OUT_DIR / f"{clean_path}.html",
        WEB_OUT_DIR / clean_path / "index.html",
    ]
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
            if not resolved.is_relative_to(base):
                continue
            if resolved.is_file():
                headers = _NO_STORE if resolved.suffix == ".html" else {}
                return FileResponse(resolved, headers=headers)
        except Exception:
            continue

    raise HTTPException(status_code=404, detail="Not Found")


