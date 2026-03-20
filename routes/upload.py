"""
Upload Routes — upload resumes and trigger the processing pipeline.
"""
import os
import uuid
import logging
from fastapi import APIRouter, Request, UploadFile, File, Form
from fastapi.responses import RedirectResponse, JSONResponse
from core.database import (
    create_resume, create_candidate, create_score,
    get_job_by_id,
)
from core.parser import extract_text
from core.extractor import extract_info
from core.llm_parser import extract_info_llm, PROVIDER_MODELS, _llm_instances
from core.scorer import compute_scores
import config

router = APIRouter(prefix="/upload", tags=["upload"])


@router.get("/{job_id}")
async def upload_page(request: Request, job_id: int):
    """Show the upload form for a specific job."""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    job = get_job_by_id(job_id)
    if not job or job["user_id"] != user_id:
        return RedirectResponse(url="/dashboard", status_code=303)

    # Only show providers that have an API key configured
    available = {p: m for p, m in PROVIDER_MODELS.items() if p in _llm_instances}

    return request.app.state.templates.TemplateResponse(
        "upload.html",
        {
            "request": request,
            "job": job,
            "username": request.session.get("username"),
            "provider_models": available,
        },
    )


@router.post("/{job_id}")
async def upload_resumes(
    request: Request,
    job_id: int,
    files: list[UploadFile] = File(...),
    provider: str = Form("google"),
):
    """Upload and process multiple resume files."""
    user_id = request.session.get("user_id")
    if not user_id:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    job = get_job_by_id(job_id)
    if not job or job["user_id"] != user_id:
        return JSONResponse({"error": "Job not found"}, status_code=404)

    os.makedirs(config.UPLOAD_DIR, exist_ok=True)

    results = []
    required_skills = [s.strip() for s in job["required_skills"].split(",") if s.strip()]
    job_desc = job.get("description", "") or job["title"]

    for file in files:
        result = await _process_single_file(
            file, job_id, job, required_skills, job_desc, provider=provider,
        )
        results.append(result)

    return JSONResponse({"results": results, "job_id": job_id})


async def _process_single_file(
    file: UploadFile, job_id: int, job: dict,
    required_skills: list, job_desc: str,
    provider: str = "google",
) -> dict:
    """Process a single uploaded resume file through the full pipeline."""
    original_name = file.filename
    ext = os.path.splitext(original_name)[1].lower()

    # Validate extension
    if ext not in config.ALLOWED_EXTENSIONS:
        return {"file": original_name, "status": "error", "message": f"Unsupported file type: {ext}"}

    # Save file with UUID name
    stored_name = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(config.UPLOAD_DIR, stored_name)

    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
    except Exception as e:
        return {"file": original_name, "status": "error", "message": f"Save failed: {e}"}

    # 1. Extract text
    raw_text = extract_text(file_path)
    if not raw_text.strip():
        # Still store the resume but mark as parse failure
        resume_id = create_resume(job_id, original_name, stored_name, file_path, ext)
        candidate_id = create_candidate(
            resume_id, job_id, "", "", "", 0, "", "", "", raw_text, parsed_ok=False
        )
        create_score(candidate_id, job_id, 0, 0, 0, 0, "rejected")
        return {"file": original_name, "status": "warning", "message": "Could not extract text"}

    # 2. Extract structured info — try LLM first, fall back to NLP
    info = None
    parse_method = "nlp"
    parse_note = None
    if provider.lower() in _llm_instances:
        info, llm_fail_reason = extract_info_llm(raw_text, provider)
        if info:
            parse_method = "llm"
        else:
            parse_note = llm_fail_reason or "LLM parsing failed"
            logging.warning(f"[Upload] LLM parsing failed for '{original_name}': {parse_note}. Falling back to NLP.")
    else:
        parse_note = f"No API key configured for '{provider.capitalize()}' — used NLP fallback"
    if info is None:
        info = extract_info(raw_text)

    # 3. Store resume record
    resume_id = create_resume(job_id, original_name, stored_name, file_path, ext)

    # 4. Store candidate record
    skills_str = ", ".join(info["skills"]) if info["skills"] else ""
    orgs_str = ", ".join(info["organizations"]) if info["organizations"] else ""
    candidate_id = create_candidate(
        resume_id, job_id,
        info["name"], info["email"], info["phone"],
        info["experience_years"], info["education"],
        skills_str, orgs_str, raw_text,
    )

    # 5. Compute scores
    scores = compute_scores(
        candidate_skills=info["skills"],
        required_skills=required_skills,
        resume_text=raw_text,
        job_description=job_desc,
        candidate_exp=info["experience_years"],
        required_exp=job.get("min_experience", 0),
        candidate_edu=info["education"],
        required_edu=job.get("education", ""),
    )

    # 6. Store scores
    create_score(
        candidate_id, job_id,
        scores["skill_score"], scores["semantic_score"],
        scores["rule_score"], scores["total_score"], scores["status"],
    )

    return {
        "file": original_name,
        "status": "success",
        "candidate_name": info["name"],
        "total_score": scores["total_score"],
        "result_status": scores["status"],
        "parse_method": parse_method,
        "parse_note": parse_note,
    }
