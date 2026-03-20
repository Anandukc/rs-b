"""
Results Routes — ranked candidate lists and CSV export.
"""
import csv
import io
import os
from fastapi import APIRouter, Request, Query
from fastapi.responses import RedirectResponse, StreamingResponse, JSONResponse
from core.database import get_results_by_job, get_job_by_id, delete_candidate, get_candidate_by_id

router = APIRouter(prefix="/results", tags=["results"])


@router.get("/{job_id}")
async def results_page(request: Request, job_id: int,
                       status: str = Query(default="all")):
    """Display ranked candidates for a job."""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    job = get_job_by_id(job_id)
    if not job or job["user_id"] != user_id:
        return RedirectResponse(url="/dashboard", status_code=303)

    candidates = get_results_by_job(job_id, status_filter=status)

    return request.app.state.templates.TemplateResponse(
        "results.html",
        {
            "request": request,
            "job": job,
            "candidates": candidates,
            "current_status": status,
            "username": request.session.get("username"),
        },
    )


@router.delete("/{job_id}/candidate/{candidate_id}")
async def delete_candidate_route(request: Request, job_id: int, candidate_id: int):
    """Delete a candidate from results."""
    user_id = request.session.get("user_id")
    if not user_id:
        return JSONResponse({"error": "Not authenticated"}, status_code=401)

    job = get_job_by_id(job_id)
    if not job or job["user_id"] != user_id:
        return JSONResponse({"error": "Not authorized"}, status_code=403)

    candidate = get_candidate_by_id(candidate_id)
    if not candidate or candidate.get("job_id") != job_id:
        return JSONResponse({"error": "Candidate not found"}, status_code=404)

    resume = delete_candidate(candidate_id)
    # Remove uploaded file from disk
    if resume and resume.get("file_path"):
        try:
            os.remove(resume["file_path"])
        except OSError:
            pass

    return JSONResponse({"success": True, "candidate_id": candidate_id})


@router.get("/{job_id}/export")
async def export_csv(request: Request, job_id: int):
    """Export results as CSV."""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    job = get_job_by_id(job_id)
    if not job or job["user_id"] != user_id:
        return RedirectResponse(url="/dashboard", status_code=303)

    candidates = get_results_by_job(job_id)

    # Build CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Rank", "Name", "Email", "Phone", "Skills",
        "Experience (Years)", "Education",
        "Skill Score", "Semantic Score", "Rule Score",
        "Total Score", "Status"
    ])

    for i, c in enumerate(candidates, 1):
        writer.writerow([
            i, c["name"], c["email"], c["phone"], c["skills"],
            c["experience_years"], c["education"],
            c["skill_score"], c["semantic_score"], c["rule_score"],
            c["total_score"], c["status"],
        ])

    output.seek(0)
    filename = f"results_job_{job_id}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
