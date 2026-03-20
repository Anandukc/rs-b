"""
ResumeBot — FastAPI Application Entry Point
"""
import os
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

import config
from core.models import model_loader
from core.database import init_db
from core.llm_parser import init_llm_models
from routes import auth, jobs, upload, results, candidate


# ─── Create FastAPI app ─────────────────────────────────────────────────────
app = FastAPI(title="ResumeBot", description="AI-Powered Resume Screening Bot")

# ─── Middleware ──────────────────────────────────────────────────────────────
app.add_middleware(SessionMiddleware, secret_key=config.SECRET_KEY,
                   max_age=config.SESSION_MAX_AGE)

# ─── Static files ───────────────────────────────────────────────────────────
app.mount("/static", StaticFiles(directory=os.path.join(config.BASE_DIR, "static")),
          name="static")

# ─── Templates ──────────────────────────────────────────────────────────────
templates = Jinja2Templates(directory=os.path.join(config.BASE_DIR, "templates"))


# ─── Startup Event ──────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    """Load ML models and verify DB connection on startup."""
    # Ensure upload directory exists
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)

    # Load ML models once
    print("=" * 60)
    print("  ResumeBot — Starting up...")
    print("=" * 60)
    model_loader.load()

    # Load LLM models (Google / Groq) once
    init_llm_models()

    # Verify database connection
    init_db()
    print("=" * 60)
    print("  ResumeBot — Ready!")
    print("=" * 60)


# ─── Share templates with routes via app.state ───────────────────────────────
app.state.templates = templates

# ─── Include Routers ─────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(upload.router)
app.include_router(results.router)
app.include_router(candidate.router)


# ─── Page Routes ─────────────────────────────────────────────────────────────
@app.get("/")
async def landing_page(request: Request):
    """Landing page."""
    if request.session.get("user_id"):
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse("landing.html", {"request": request})


@app.get("/login")
async def login_page(request: Request):
    """Login page."""
    if request.session.get("user_id"):
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/register")
async def register_page(request: Request):
    """Register page."""
    if request.session.get("user_id"):
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/dashboard")
async def dashboard_page(request: Request):
    """Dashboard — redirect to jobs list."""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    return RedirectResponse(url="/jobs", status_code=303)
