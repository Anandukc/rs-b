"""
Candidate Detail Route — full analysis view for a single candidate.
"""
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from core.database import get_candidate_by_id, get_job_by_id
from core.scorer import get_matched_missing_skills

router = APIRouter(prefix="/candidate", tags=["candidate"])


@router.get("/{candidate_id}")
async def candidate_detail(request: Request, candidate_id: int):
    """Show detailed analysis for a candidate."""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    candidate = get_candidate_by_id(candidate_id)
    if not candidate:
        return RedirectResponse(url="/dashboard", status_code=303)

    job = get_job_by_id(candidate["job_id"])
    if not job or job["user_id"] != user_id:
        return RedirectResponse(url="/dashboard", status_code=303)

    # Compute matched vs missing skills
    candidate_skills = [s.strip() for s in (candidate.get("skills") or "").split(",") if s.strip()]
    required_skills = [s.strip() for s in (job.get("required_skills") or "").split(",") if s.strip()]
    skill_analysis = get_matched_missing_skills(candidate_skills, required_skills)

    return request.app.state.templates.TemplateResponse(
        "candidate_detail.html",
        {
            "request": request,
            "candidate": candidate,
            "job": job,
            "skill_analysis": skill_analysis,
            "username": request.session.get("username"),
        },
    )
