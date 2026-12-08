"""
FastAPI Application Entrypoint
===============================
Initializes the FastAPI app with CORS middleware, static dashboard mounting, and routes.
"""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from src.api.billing_routes import router as billing_router
from src.api.crucible_routes import router as crucible_router
from src.api.ops_auth import resolve_ops_staff
from src.api.ops_oidc import router as ops_oidc_router
from src.api.ops_routes import router as ops_router
from src.api.ops_work_routes import router as ops_work_router
from src.api.pipeline_routes import router as pipeline_router
from src.api.routes import router
from src.api.webhooks import router as webhooks_router
from src.config import get_settings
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
    allow_origins=get_settings().cors_allowed_origins,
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

app.include_router(router)
app.include_router(crucible_router)
app.include_router(billing_router)
app.include_router(pipeline_router)
app.include_router(webhooks_router)
app.include_router(ops_router)
app.include_router(ops_work_router)
app.include_router(ops_oidc_router)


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

