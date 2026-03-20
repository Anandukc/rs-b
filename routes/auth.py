"""
Auth Routes — registration, login, logout with bcrypt + sessions.
"""
from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse
import bcrypt
from core.database import create_user, get_user_by_email

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register")
async def register(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
):
    """Register a new user."""
    # Check if user already exists
    existing = get_user_by_email(email)
    if existing:
        return request.app.state.templates.TemplateResponse(
            "register.html",
            {"request": request, "error": "Email already registered."},
        )

    # Hash password
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    create_user(username, email, hashed)

    return RedirectResponse(url="/login?registered=1", status_code=303)


@router.post("/login")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    """Log in a user."""
    user = get_user_by_email(email)
    if not user:
        return request.app.state.templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid email or password."},
        )

    if not bcrypt.checkpw(password.encode("utf-8"), user["password"].encode("utf-8")):
        return request.app.state.templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid email or password."},
        )

    # Set session
    request.session["user_id"] = user["id"]
    request.session["username"] = user["username"]

    return RedirectResponse(url="/dashboard", status_code=303)


@router.get("/logout")
async def logout(request: Request):
    """Log out the current user."""
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)
