"""
Job Routes — create and list job postings.
"""
from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse
from core.database import create_job, get_jobs_by_user, get_job_by_id, get_candidate_count_by_job

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("")
async def list_jobs(request: Request):
    """List all jobs for the logged-in user."""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    jobs = get_jobs_by_user(user_id)
    # Attach candidate counts
    for job in jobs:
        job["candidate_count"] = get_candidate_count_by_job(job["id"])

    return request.app.state.templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "jobs": jobs, "username": request.session.get("username")},
    )


@router.get("/new")
async def new_job_form(request: Request):
    """Show the create-job form."""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    return request.app.state.templates.TemplateResponse(
        "new_job.html",
        {"request": request, "username": request.session.get("username")},
    )


@router.post("/create")
async def create_job_route(
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    required_skills: str = Form(...),
    min_experience: int = Form(0),
    education: str = Form(""),
):
    """Create a new job posting."""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    create_job(user_id, title, description, required_skills, min_experience, education)
    return RedirectResponse(url="/dashboard", status_code=303)
