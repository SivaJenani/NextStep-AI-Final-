import asyncio
import json
import logging
import os
import re
import time
from functools import lru_cache
import httpx
from urllib.parse import urlparse
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from typing import Optional

from env_config import load_backend_env

load_backend_env()

import career_content
import career_links
import catalog_store
import course_sources
import live_jobs
import models
import schemas
from auth import (
    authenticate_user,
    create_access_token,
    get_current_user,
    get_password_hash,
)
from database import get_db, init_db
from employer_api import router as employer_router
from google_auth import router as google_auth_router
from password_reset import router as password_reset_router
from fraud_detector import analyze_job_posting
from interview_module import generate_interview_pack
from job_api import derive_company_trends, fetch_jobs, fetch_jobs_with_status
from job_api import router as job_router
from ml_ranker import build_skill_dashboard, generate_resume_audit, normalize_skills, rank_jobs, _tokenize_resume_role, suggest_roles_by_skills
from notification_service import start_scheduler, stop_scheduler, upsert_subscription
from resume_parser import analyze_documents
from roadmap_generator import generate_learning_roadmap
from pdf_generator import generate_pdf_from_html

from semantic_recommender import SemanticRecommender
from job_service import get_all_jobs


logger = logging.getLogger(__name__)
BACKEND_DIR = Path(__file__).resolve().parent
MEDIA_DIR = BACKEND_DIR / "media"
INTERVIEW_RECORDINGS_DIR = MEDIA_DIR / "interview_recordings"
INTERVIEW_RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def _get_local_whisper_model():
    """Load Faster-Whisper once per backend process; model files are cached locally."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Local audio transcription is not installed. Activate the backend virtual environment and run: python -m pip install faster-whisper",
        ) from exc

    return WhisperModel(
        os.getenv("WHISPER_MODEL", "base"),
        device=os.getenv("WHISPER_DEVICE", "cpu"),
        compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
    )

# ---------------------------------------------------------------------
# Redis (optional)
# ---------------------------------------------------------------------
try:
    import redis

    redis_client = redis.Redis(
        host="localhost",
        port=6379,
        decode_responses=True,
        socket_connect_timeout=2,
    )
    redis_client.ping()
except Exception:
    logger.warning("Redis not available; caching and feedback will use in-memory fallback.")
    redis_client = None

# ---------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------
app = FastAPI(
    title="AI Smart Career Guidance and Job Recommendation API",
    description="FastAPI backend for real-time job recommendations, skill gap analysis, roadmap generation, and career mentoring.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "https://nextsteppro.in",
        "https://www.nextsteppro.in",
    ],
    allow_origin_regex=r"https://.*\.ngrok-free\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    start_scheduler()

app.state.recommender = SemanticRecommender()

app.include_router(password_reset_router)
app.include_router(google_auth_router)
app.include_router(job_router)
app.include_router(employer_router)
app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")
# ---------------------------------------------------------------------
# Startup / Shutdown
# ---------------------------------------------------------------------
def seed_catalog():
    """First-run seed of the job boards and the learning catalogue.

    Both tables are content: after this runs once they are edited from the
    admin screen, not from code.
    """
    try:
        from database import SessionLocal

        session = SessionLocal()
        try:
            boards = catalog_store.seed_job_boards(session)
            items = catalog_store.seed_learning(session, career_content.seed_rows())
            if boards or items:
                logger.info("Seeded %d job boards and %d learning items.", boards, items)
        finally:
            session.close()
    except Exception:
        logger.exception("Could not seed the job board or learning tables")
@app.on_event("startup")
async def on_startup():
    init_db()
    seed_catalog()
    start_scheduler()

    # Load DB jobs into semantic recommender (FAISS index build)
    jobs = get_all_jobs()
    app.state.recommender.fit(jobs)

    logger.info("Semantic recommender loaded with %d jobs.", len(jobs))


@app.on_event("shutdown")
async def on_shutdown():
    stop_scheduler()


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def get_profile_or_404(db: Session, user_id: int):
    profile = db.query(models.Profile).filter(models.Profile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found. Create a profile first.")
    return profile


def get_job_or_404(db: Session, job_id: int) -> models.Job:
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


def serialize_hybrid_job(job: models.Job) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company or "Unknown company",
        "location": job.location or "Remote",
        "stipend_salary": job.stipend_salary or job.salary_range or "Not disclosed",
        "job_type": job.job_type or "internal",
        "apply_url": job.apply_url,
        "description": job.description,
    }


# ---------------------------------------------------------------------
# Hybrid Job Apply System
# ---------------------------------------------------------------------
@app.post("/jobs", response_model=schemas.JobOut, status_code=status.HTTP_201_CREATED)
def create_job(payload: schemas.JobCreate, db: Session = Depends(get_db)):
    job = models.Job(
        title=payload.title.strip(),
        company=payload.company.strip(),
        location=payload.location.strip(),
        stipend_salary=payload.stipend_salary.strip(),
        salary_range=payload.stipend_salary.strip(),
        job_type=payload.job_type,
        apply_url=payload.apply_url,
        description=(payload.description or "").strip() or None,
        source="saas",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return serialize_hybrid_job(job)


@app.get("/jobs", response_model=list[schemas.JobOut])
def list_jobs(db: Session = Depends(get_db)):
    jobs = db.query(models.Job).order_by(models.Job.created_at.desc()).all()
    return [serialize_hybrid_job(job) for job in jobs]


@app.delete("/api/bookmarks/{job_id}", response_model=schemas.BookmarkOut)
def remove_bookmark(job_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    bookmark = db.query(models.Bookmark).filter(models.Bookmark.user_id == user.id, models.Bookmark.job_id == job_id).first()
    if not bookmark:
        raise HTTPException(status_code=404, detail="Bookmark not found")

    db.delete(bookmark)
    db.commit()
    return bookmark

@app.post("/api/generate-pdf")
def generate_pdf(request: schemas.GeneratePDFRequest, user: models.User = Depends(get_current_user)):
    try:
        from fpdf import FPDF
    except ImportError:
        raise HTTPException(status_code=500, detail="fpdf2 is not installed.")
        
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    
    # Title
    pdf.set_font("Helvetica", style="B", size=16)
    pdf.cell(0, 10, request.title, ln=True, align='C')
    pdf.ln(10)
    
    # Body
    pdf.set_font("Helvetica", size=11)
    # Basic markdown cleanup for fpdf
    text = request.content.replace("**", "").replace("*", "")
    pdf.multi_cell(0, 7, text)
    
    pdf_bytes = pdf.output()
    return Response(content=pdf_bytes, media_type="application/pdf", headers={
        "Content-Disposition": f"attachment; filename=\"{request.title}.pdf\""
    })

@app.get("/jobs/live")
async def live_openings(
    role: str = Query(..., min_length=2, max_length=120),
    limit: int = Query(12, ge=1, le=30),
    current_user: models.User = Depends(get_current_user),
):
    """Openings that match the role, straight from the companies' own job boards."""
    return await live_jobs.openings_for_role(role, limit=limit)


@app.get("/jobs/{job_id}", response_model=schemas.JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    return serialize_hybrid_job(get_job_or_404(db, job_id))


@app.post("/apply", response_model=schemas.ApplicationOut, status_code=status.HTTP_201_CREATED)
def apply_for_internal_job(payload: schemas.ApplicationCreate, db: Session = Depends(get_db)):
    job = get_job_or_404(db, payload.job_id)
    if job.job_type != "internal":
        raise HTTPException(
            status_code=400,
            detail="This is an external job. Please apply on the company website.",
        )

    application = models.Application(
        job_id=job.id,
        user_name=payload.user_name.strip(),
        email=str(payload.email),
        resume_link=payload.resume_link.strip(),
        cover_letter=(payload.cover_letter or "").strip() or None,
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    
    # Gamification
    user = db.query(models.User).filter(models.User.email == application.email).first()
    if user:
        profile = db.query(models.Profile).filter(models.Profile.user_id == user.id).first()
        if profile:
            profile.weekly_applications += 1
            if "first_application" not in profile.badges:
                profile.badges = list(profile.badges) + ["first_application"]
            db.commit()
            
    return application


def _recording_public_path(stored_filename: str) -> str:
    return f"/media/interview_recordings/{stored_filename}"


def _serialize_interview_recording(recording: models.InterviewRecording) -> dict:
    return {
        "id": recording.id,
        "target_role": recording.target_role,
        "question_key": recording.question_key,
        "question_type": recording.question_type,
        "question_index": recording.question_index,
        "question_text": recording.question_text,
        "original_filename": recording.original_filename,
        "content_type": recording.content_type,
        "file_size": recording.file_size,
        "file_url": _recording_public_path(recording.stored_filename),
        "created_at": recording.created_at,
        "updated_at": recording.updated_at,
    }


def build_search_profile(profile, mode: str, location: str | None = None, desired_role: str | None = None):
    resolved_location = (location if location is not None else profile.location) or ""
    if resolved_location.strip().lower() in {"", "remote", "anywhere", "worldwide", "global", "online"} and os.getenv("RAPIDAPI_MARKET", "in").lower() == "in":
        resolved_location = "India"
    resolved_role = desired_role if desired_role is not None else profile.desired_role

    return SimpleNamespace(
        skills=profile.skills or [],
        domain=profile.domain,
        location=resolved_location,
        years_of_experience=getattr(profile, "years_of_experience", 0.0) or 0.0,
        experience_level=profile.experience_level,
        mode=mode,
        desired_role=resolved_role,
        resume_text=getattr(profile, "resume_text", None) or "",
    )


async def _fetch_and_rank_role(s_role, role_info, profile, mode, location):
    s_search_profile = build_search_profile(profile, mode, location=location, desired_role=s_role)
    s_jobs, _, _ = await fetch_jobs_with_status(
        s_search_profile,
        mode_override=mode,
        limit=10,
        query=s_role
    )
    s_ranked = rank_jobs(s_search_profile, s_jobs, top_n=3)
    enriched_s_jobs = []
    for job in s_ranked["jobs"]:
        fraud = analyze_job_posting(job)
        enriched_s_jobs.append({**job, **fraud})
    return {
        "role": s_role,
        "match_score": role_info["match_score"],
        "matched_skills": role_info["matched_skills"],
        "missing_skills": role_info["missing_skills"],
        "opportunities": enriched_s_jobs
    }


async def build_recommendation_bundle(
    profile,
    mode: str,
    query: str | None = None,
    location: str | None = None,
    include_roadmap: bool = False,
) -> dict:
    search_profile = build_search_profile(profile, mode, location=location, desired_role=query)

    jobs, job_feed_status, job_feed_message = await fetch_jobs_with_status(
        search_profile,
        mode_override=mode,
        limit=60,
        query=query,
    )
    ranked = rank_jobs(search_profile, jobs, top_n=10)

    enriched_jobs = []
    for job in ranked["jobs"]:
        fraud = analyze_job_posting(job)
        enriched_jobs.append({**job, **fraud})

    target_role = query or search_profile.desired_role or (
        enriched_jobs[0]["job_title"] if enriched_jobs else f"{search_profile.domain} {mode}"
    )

    company_source_jobs = jobs or enriched_jobs
    top_companies = derive_company_trends(
        company_source_jobs,
        preferred_location=search_profile.location,
        preferred_role=target_role,
        top_n=20,
    )

    dashboard = build_skill_dashboard(search_profile, enriched_jobs)
    roadmap = None
    if include_roadmap:
        top_readiness_score = enriched_jobs[0]["job_readiness_score"] if enriched_jobs else None
        roadmap = generate_learning_roadmap(
            target_role,
            dashboard["missing_skills"],
            search_profile.domain,
            mode,
            current_skills=search_profile.skills,
            experience_level=search_profile.experience_level,
            years_of_experience=search_profile.years_of_experience,
            location=search_profile.location,
            current_readiness_score=top_readiness_score,
            matched_skills=dashboard["matched_skills"],
            trending_skills=ranked["trending_skills"],
        )

    # Suggest roles based on skills and fetch their opportunities concurrently
    user_skills = getattr(profile, "skills", []) or []
    suggested_roles = suggest_roles_by_skills(user_skills, domain=getattr(profile, "domain", None))
    
    tasks = [
        _fetch_and_rank_role(role_info["role"], role_info, profile, mode, location)
        for role_info in suggested_roles
    ]
    skill_based_recommendations = await asyncio.gather(*tasks) if tasks else []

    return {
        "mode": mode,
        "profile_snapshot": {
            "skills": search_profile.skills,
            "domain": search_profile.domain,
            "location": search_profile.location,
            "years_of_experience": search_profile.years_of_experience,
            "experience_level": search_profile.experience_level,
            "desired_role": search_profile.desired_role,
        },
        "job_feed_status": job_feed_status,
        "job_feed_message": job_feed_message,
        "jobs": enriched_jobs,
        "top_companies": top_companies,
        "trending_skills": ranked["trending_skills"],
        "matched_skills": dashboard["matched_skills"],
        "missing_skills": dashboard["missing_skills"],
        "project_suggestions": ranked["project_suggestions"],
        "roadmap": roadmap,
        "gap_chart": dashboard["gap_chart"],
        "family_gaps": dashboard["family_gaps"],
        "quick_win_skills": dashboard["quick_win_skills"],
        "micro_gap_summary": dashboard["micro_gap_summary"],
        "skill_dna_profiles": dashboard.get("skill_dna_profiles", []),
        "skill_based_recommendations": skill_based_recommendations,
    }


async def build_resume_audit_payload(profile, role: str | None = None) -> dict:
    audit_profile = build_search_profile(profile, profile.mode, desired_role=role)
    target_role = role or audit_profile.desired_role or f"{audit_profile.domain} {audit_profile.mode}"
    jobs = await fetch_jobs(audit_profile, mode_override=audit_profile.mode, limit=30, query=target_role)
    return generate_resume_audit(audit_profile, jobs, target_role=target_role)


def _format_short_list(items: list[str] | None, limit: int = 3, fallback: str = "no strong signals yet") -> str:
    cleaned = [str(item).strip() for item in (items or []) if str(item).strip()]
    if not cleaned:
        return fallback
    return ", ".join(cleaned[:limit])


def _pick_best_bookmark(bookmarks: list[models.Bookmark]) -> models.Bookmark | None:
    if not bookmarks:
        return None
    return max(bookmarks, key=lambda item: (float(item.readiness_score or 0), float(item.ai_score or 0)))


def _get_openai_chat_model() -> str:
    return (os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini") or "gpt-4o-mini").strip()


def _normalize_chat_messages(messages: list[schemas.ChatMessage] | None) -> list[dict]:
    normalized: list[dict] = []
    for item in messages or []:
        role = (getattr(item, "role", "") or "").strip().lower()
        text = (getattr(item, "text", "") or "").strip()
        if role not in {"user", "assistant"} or not text:
            continue
        normalized.append({"role": role, "text": text[:4000]})
    return normalized[-6:]


def _generate_offline_chat_answer(question: str, profile, recommendation_bundle: dict | None = None) -> str:
    bundle = recommendation_bundle or {}
    role = profile.desired_role or f"{profile.domain} {profile.mode}" or "your target role"
    skills = [str(skill) for skill in (profile.skills or []) if str(skill).strip()]
    gaps = [str(skill) for skill in bundle.get("missing_skills", []) if str(skill).strip()]
    question_lower = question.lower()
    lines = ["Offline career guidance is active because no AI provider is available."]

    if any(term in question_lower for term in ("interview", "question", "mock")):
        pack = generate_interview_pack(role, skills, profile.experience_level or "early career")
        lines.extend(["", f"Practice these questions for {role}:"])
        lines.extend(f"- {item}" for item in pack["technical_questions"][:3])
        lines.extend(f"- {item}" for item in pack["hr_questions"][:2])
    elif any(term in question_lower for term in ("job", "opening", "apply", "role")):
        jobs = bundle.get("jobs", [])
        if jobs:
            lines.extend(["", f"Available matches for {role}:"])
            lines.extend(
                f"- {job.get('job_title', 'Role')} at {job.get('company_name') or 'Company'}"
                for job in jobs[:3]
            )
        else:
            lines.extend(["", f"I don't have role matches for {role} in the current results. Try a broader role or location."])
    elif any(term in question_lower for term in ("skill", "learn", "gap", "missing")):
        if gaps:
            lines.extend(["", "Skills to prioritize from the current role matches:", f"- {', '.join(gaps[:5])}"])
        elif skills:
            lines.extend(["", f"Your profile lists: {', '.join(skills[:8])}.", "Add a target role or refresh recommendations to calculate role-specific gaps."])
        else:
            lines.extend(["", "Add skills and a target role to your profile to get a personalized skill-gap plan."])
    elif "resume" in question_lower or "ats" in question_lower:
        if profile.resume_text:
            lines.extend(["", f"Your resume is available for a {role} review. Open Resume to see the audit and apply its highest-impact suggestions."])
        else:
            lines.extend(["", "Upload a PDF resume from the Resume page to get an ATS and skill-gap review."])
    else:
        lines.extend(["", f"For a {role} path, choose one role-relevant project, document its results, and compare its skills with current job matches."])
        if skills:
            lines.append(f"Your profile currently lists: {', '.join(skills[:8])}.")

    return "\n".join(lines)


def _offline_chat_result(question: str, profile, recommendation_bundle: dict | None = None) -> tuple[str, str, str, list[str]]:
    return (
        _generate_offline_chat_answer(question, profile, recommendation_bundle),
        "offline",
        "career-guide-rules-v1",
        _generate_suggestions(question, profile, recommendation_bundle),
    )


def _build_openai_chat_context(
    question: str,
    profile,
    recommendation_bundle: dict | None = None,
    resume_audit: dict | None = None,
    bookmarks: list[models.Bookmark] | None = None,
) -> dict:
    bundle = recommendation_bundle or {}
    jobs = bundle.get("jobs", [])
    roadmap = bundle.get("roadmap") or {}
    best_bookmark = _pick_best_bookmark(bookmarks or [])

    top_jobs = [
        {
            "title": job.get("job_title"),
            "company": job.get("company_name"),
            "location": job.get("location"),
            "readiness_score": round(float(job.get("job_readiness_score") or 0), 1),
            "ai_match_score": round(float(job.get("ai_score") or 0), 1),
            "matched_skills": (job.get("matched_skills") or [])[:5],
            "missing_skills": (job.get("missing_skills") or [])[:5],
        }
        for job in jobs[:4]
    ]

    bookmark_cards = [
        {
            "title": item.job_title,
            "company": item.company_name,
            "status": item.status,
            "readiness_score": round(float(item.readiness_score or 0), 1),
            "ai_match_score": round(float(item.ai_score or 0), 1),
        }
        for item in (bookmarks or [])[:4]
    ]

    roadmap_summary = {
        "target_role": roadmap.get("target_role"),
        "summary": roadmap.get("summary"),
        "first_stage": roadmap.get("stages", [{}])[0] if roadmap.get("stages") else None,
        "recommended_projects": roadmap.get("recommended_projects", [])[:3],
    }

    resume_summary = None
    if resume_audit:
        resume_summary = {
            "target_role": resume_audit.get("target_role"),
            "overall_score": round(float(resume_audit.get("overall_score") or 0), 1),
            "matched_keywords": (resume_audit.get("matched_keywords") or [])[:8],
            "missing_keywords": (resume_audit.get("missing_keywords") or [])[:8],
            "improvement_tips": (resume_audit.get("improvement_tips") or [])[:4],
            "suggested_summary": resume_audit.get("suggested_summary"),
        }

    return {
        "user_question": question.strip(),
        "profile": {
            "domain": profile.domain,
            "desired_role": profile.desired_role,
            "mode": profile.mode,
            "location": profile.location,
            "experience_level": profile.experience_level,
            "years_of_experience": getattr(profile, "years_of_experience", 0.0) or 0.0,
            "skills": (profile.skills or [])[:12],
        },
        "recommendations": {
            "matched_skills": (bundle.get("matched_skills") or [])[:8],
            "missing_skills": (bundle.get("missing_skills") or [])[:8],
            "trending_skills": (bundle.get("trending_skills") or [])[:8],
            "project_suggestions": [
                {
                    "title": project.get("title"),
                    "level": project.get("level"),
                    "skills": (project.get("skills") or [])[:6],
                }
                for project in (bundle.get("project_suggestions") or [])[:3]
            ],
            "top_jobs": top_jobs,
        },
        "resume_audit": resume_summary,
        "bookmarks": {
            "best_fit": {
                "title": best_bookmark.job_title,
                "company": best_bookmark.company_name,
                "status": best_bookmark.status,
                "readiness_score": round(float(best_bookmark.readiness_score or 0), 1),
                "ai_match_score": round(float(best_bookmark.ai_score or 0), 1),
            }
            if best_bookmark
            else None,
            "recent_saved_jobs": bookmark_cards,
        },
        "roadmap": roadmap_summary,
    }


def get_live_market_context(role: str, question: str) -> str:
    try:
        from duckduckgo_search import DDGS
        query = f"{role} {question} 2026 tech trends jobs"
        results = DDGS().text(query, max_results=3)
        if not results:
            return ""
        context = "LIVE JOB MARKET CONTEXT (DuckDuckGo Search Results):\n"
        for r in results:
            context += f"- {r.get('body', '')}\n"
        return context
    except Exception as exc:
        logger.warning(f"Live market search failed: {exc}")
        return ""


async def generate_ai_chat_response(
    question: str,
    profile,
    messages: list[schemas.ChatMessage] | None = None,
    recommendation_bundle: dict | None = None,
    resume_audit: dict | None = None,
    bookmarks: list[models.Bookmark] | None = None,
) -> tuple[str, str, str, list[str]]:
    context_payload = _build_openai_chat_context(
        question,
        profile,
        recommendation_bundle=recommendation_bundle,
        resume_audit=resume_audit,
        bookmarks=bookmarks,
    )
    history = _normalize_chat_messages(messages)
    # Detect Mock Interview Mode
    is_interview_mode = False
    if "start mock interview" in question.lower():
        is_interview_mode = True
    else:
        for msg in reversed(history):
            text_lower = msg["text"].lower()
            if "end interview" in text_lower or "stop interview" in text_lower or "exit interview" in text_lower:
                is_interview_mode = False
                break
            if "start mock interview" in text_lower:
                is_interview_mode = True
                break

    if is_interview_mode:
        system_prompt = (
            f"You are a strict Senior Hiring Manager interviewing the user for a {profile.desired_role or 'Tech'} position. "
            "Follow these rules exactly:\n"
            "1. Ask ONE interview question at a time. Alternate between technical and behavioral.\n"
            "2. Wait for the user's answer.\n"
            "3. Grade their previous answer out of 10, provide 1 sentence of critical feedback, and then ask the NEXT question.\n"
            "4. Do NOT break character. Be professional, slightly demanding, but constructive.\n"
            "5. If they say 'end interview', summarize their overall performance."
        )
    else:
        system_prompt = (
            "You are an AI career mentor inside a job-search platform. "
            "Answer using only the provided user context when possible, and be specific to that context. "
            "If data is missing, say what is missing instead of inventing details. "
            "Keep answers practical, encouraging, and concise. "
            "For resume-bullet rewrites, return 3 strong versions plus 1 short metric tip. "
            "For role-fit or saved-job questions, compare the concrete jobs in context. "
            "For skills or roadmap questions, prioritize the highest-impact next steps. "
            "When the user asks for learning platforms, suggest only the single most required platform or resource for each highest-priority skill gap; do not list every platform.\n"
            "CRITICAL: If you generate a full Cover Letter or a tailored Resume for the user, wrap the document content in special tags so the frontend can generate a PDF. Format exactly like this: [DOCUMENT: Cover Letter] (Document text here) [/DOCUMENT]. Do not use markdown code blocks for the document itself inside the tags."
        )

    live_context = await asyncio.to_thread(get_live_market_context, profile.desired_role or "Software Engineer", question)
    if live_context:
        system_prompt += f"\n\n{live_context}\nIMPORTANT: Explicitly integrate the live market context above into your answer to provide grounded, up-to-date reality checks."

    q_lower = question.lower()
    if any(kw in q_lower for kw in ["apply", "openings", "hire", "find jobs", "what jobs"]):
        try:
            from job_api import fetch_jobs
            live_jobs = await fetch_jobs(profile, limit=3)
            if live_jobs:
                jobs_context = "LIVE OPEN JOBS FOR USER (Fetched right now):\n"
                for i, job in enumerate(live_jobs[:3], 1):
                    jobs_context += f"Job {i}: {job.get('job_title', job.get('title'))} at {job.get('company_name')}\n"
                    jobs_context += f"Description Snippet: {str(job.get('description', ''))[:300]}...\n\n"
                system_prompt += f"\n\n{jobs_context}\nIMPORTANT INSTRUCTION: The user wants actionable job recommendations. Analyze these real open jobs against their resume. Provide a match analysis and write a custom cover letter paragraph explaining how their experience fits one of these real roles."
        except Exception as exc:
            logger.warning(f"Live job fetch failed: {exc}")

    input_messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "system",
            "content": (
                "User career context:\n"
                f"{json.dumps(context_payload, ensure_ascii=True, indent=2)}"
            ),
},
    ]
    for _idx, item in enumerate(history):
        input_messages.append({"role": item["role"], "content": item["text"]})
    input_messages.append({"role": "user", "content": question.strip()})

    provider = (os.getenv("CHATBOT_AI_PROVIDER") or "ollama").strip().lower()
    if provider == "ollama":
        model = (os.getenv("OLLAMA_MODEL") or "llama3.2").strip()
        ollama_url = (os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434").rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(180.0, connect=5.0)) as client:
                response = await client.post(
                    f"{ollama_url}/api/chat",
                    json={
                        "model": model,
                        "messages": input_messages,
                        "stream": False,
                        "options": {"temperature": 0.35},
                    },
                )
                if response.status_code == 404:
                    logger.warning("Ollama model '%s' is not installed; using offline career guidance.", model)
                    return _offline_chat_result(question, profile, recommendation_bundle)
                response.raise_for_status()
                answer = str(response.json().get("message", {}).get("content", "")).strip()
        except httpx.TimeoutException as exc:
            logger.warning("Ollama timed out; using offline career guidance: %s", exc)
            return _offline_chat_result(question, profile, recommendation_bundle)
        except httpx.ConnectError as exc:
            logger.warning("Ollama is unavailable; using offline career guidance: %s", exc)
            return _offline_chat_result(question, profile, recommendation_bundle)
        except HTTPException as exc:
            if exc.status_code == 404:
                logger.warning("Ollama model '%s' is not installed; using offline career guidance.", model)
                return _offline_chat_result(question, profile, recommendation_bundle)
            raise
        except httpx.HTTPError as exc:
            logger.warning("Ollama request failed; using offline career guidance: %s", exc)
            return _offline_chat_result(question, profile, recommendation_bundle)
        provider = "ollama"
    elif provider == "openai":
        api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
        if not api_key:
            logger.warning("OPENAI_API_KEY is not configured; using offline career guidance.")
            return _offline_chat_result(question, profile, recommendation_bundle)
        try:
            from openai import OpenAI
        except ImportError as exc:
            logger.warning("OpenAI SDK is unavailable; using offline career guidance: %s", exc)
            return _offline_chat_result(question, profile, recommendation_bundle)

        model = _get_openai_chat_model()
        try:
            def _run_openai_request() -> str:
                client = OpenAI(api_key=api_key, timeout=45.0)
                response = client.chat.completions.create(model=model, messages=input_messages)
                return (response.choices[0].message.content or "").strip()

            answer = await asyncio.to_thread(_run_openai_request)
        except Exception as exc:
            logger.warning("OpenAI chat failed; using offline career guidance: %s", exc)
            return _offline_chat_result(question, profile, recommendation_bundle)
    else:
        raise HTTPException(status_code=503, detail="CHATBOT_AI_PROVIDER must be set to 'ollama' or 'openai'.")

    if not answer:
        return _offline_chat_result(question, profile, recommendation_bundle)

    # Generate smart follow-up suggestions based on the question topic
    suggestions = _generate_suggestions(question, profile, recommendation_bundle)
    
    return answer, provider, model, suggestions


def _generate_suggestions(question: str, profile, recommendation_bundle: dict | None = None) -> list[str]:
    """Generate intelligent follow-up suggestions based on the conversation context."""
    question_lower = question.lower()
    suggestions = []
    bundle = recommendation_bundle or {}
    role = profile.desired_role or f"{profile.domain} {profile.mode}"
    
    if any(term in question_lower for term in ("skill", "learn", "gap", "missing")):
        suggestions = [
            "Create my learning roadmap",
            "What projects can I build?",
            "Which company hires for these skills?",
        ]
    elif any(term in question_lower for term in ("resume", "ats", "summary", "bullet")):
        suggestions = [
            "Check my resume score",
            "How to improve my keywords?",
            "Which skills are missing?",
        ]
    elif any(term in question_lower for term in ("interview", "prepare")):
        suggestions = [
            "Give me practice questions",
            "Tell me about my best project story",
            "How to answer weakness questions?",
        ]
    elif any(term in question_lower for term in ("job", "role", "career", "target", "fit")):
        suggestions = [
            "Show my top job matches",
            "What skills do I need?",
            "Create my roadmap",
        ]
    elif any(term in question_lower for term in ("bookmark", "saved")):
        suggestions = [
            "Compare my saved jobs",
            "What should I apply to?",
            "Show recommendations",
        ]
    else:
        suggestions = [
            f"What skills for {role}?",
            "Show my roadmap",
            "Improve my resume",
        ]
    
    # Add resume suggestion if user hasn't uploaded one
    if not profile.resume_text and "resume" not in suggestions:
        suggestions.append("Upload my resume")
    
    return suggestions[:3]


ROLE_REWRITE_GUIDES = {
    "internship": {
        "label": "Internship",
        "priority_keywords": ["projects", "teamwork", "problem solving"],
        "versions": [
            (
                "Version 1 - internship-ready ATS style",
                "- Built {base_phrase}, demonstrating hands-on experience with practical project work aligned to {target_label} expectations.",
            ),
            (
                "Version 2 - learning and ownership focus",
                "- Developed {base_phrase}, showing initiative, fast learning, and end-to-end ownership across the workflow.",
            ),
            (
                "Version 3 - recruiter-friendly with metrics placeholder",
                "- Delivered {base_phrase}, helping achieve [quantified result] through [feature, automation, or project contribution] in an internship-style setting.",
            ),
        ],
    },
    "backend": {
        "label": "Backend",
        "priority_keywords": ["fastapi", "api", "sql"],
        "versions": [
            (
                "Version 1 - backend ATS style",
                "- Built {base_phrase}, strengthening API, service-layer, and data workflow execution aligned to {target_label} role expectations.",
            ),
            (
                "Version 2 - system ownership focus",
                "- Developed {base_phrase}, improving backend reliability, data handling, and end-to-end server-side ownership across the workflow.",
            ),
            (
                "Version 3 - recruiter-friendly with metrics placeholder",
                "- Delivered {base_phrase}, helping support [requests, users, or workflows] through [API, auth, database, or automation] improvements.",
            ),
        ],
    },
    "frontend": {
        "label": "Frontend",
        "priority_keywords": ["react", "javascript", "ui/ux"],
        "versions": [
            (
                "Version 1 - frontend ATS style",
                "- Built {base_phrase}, creating a cleaner, more responsive user experience aligned to {target_label} role expectations.",
            ),
            (
                "Version 2 - UI and component focus",
                "- Developed {base_phrase}, improving reusable UI structure, interaction flow, and overall product usability across the experience.",
            ),
            (
                "Version 3 - recruiter-friendly with metrics placeholder",
                "- Delivered {base_phrase}, helping improve [engagement, usability, or completion rate] through [UI redesign, components, or frontend optimization].",
            ),
        ],
    },
    "data_analyst": {
        "label": "Data Analyst",
        "priority_keywords": ["sql", "excel", "data analysis"],
        "versions": [
            (
                "Version 1 - data analyst ATS style",
                "- Built {base_phrase}, turning raw information into clearer analysis, reporting, or dashboard-ready outputs aligned to {target_label} work.",
            ),
            (
                "Version 2 - insight and KPI focus",
                "- Developed {base_phrase}, improving data cleaning, KPI tracking, and decision-ready insight generation across the workflow.",
            ),
            (
                "Version 3 - recruiter-friendly with metrics placeholder",
                "- Delivered {base_phrase}, helping improve [reporting accuracy, time saved, or business insight] through [SQL, dashboarding, or analytical workflow] improvements.",
            ),
        ],
    },
    "general": {
        "label": "Target Role",
        "priority_keywords": [],
        "versions": [
            (
                "Version 1 - concise ATS style",
                "- Built {base_phrase}, improving the project with a clearer end-to-end workflow aligned to {target_label} requirements.",
            ),
            (
                "Version 2 - impact-focused",
                "- Developed {base_phrase}, strengthening product quality, technical ownership, and role-relevant execution across the full workflow.",
            ),
            (
                "Version 3 - recruiter-friendly with metrics placeholder",
                "- Delivered {base_phrase}, helping achieve [quantified result] through [specific feature, automation, or optimization].",
            ),
        ],
    },
}


def _extract_resume_bullet_text(question: str) -> str:
    prompt = (question or "").strip()
    if not prompt:
        return ""

    quoted = re.findall(r'"([^"]+)"|\'([^\']+)\'', prompt)
    for pair in quoted:
        candidate = next((item for item in pair if item), "").strip()
        if len(candidate.split()) >= 4:
            return candidate

    separators = [":", "\n"]
    for separator in separators:
        if separator in prompt:
            candidate = prompt.split(separator, 1)[1].strip()
            candidate = re.sub(r"^[\-\*\u2022]+\s*", "", candidate)
            if len(candidate.split()) >= 4:
                return candidate

    cleaned = re.sub(
        r"(?i)\b(rewrite|improve|make|convert|turn)\b.*?\b(bullet|resume bullet|project bullet)\b",
        "",
        prompt,
    ).strip(" -:.")
    return cleaned if len(cleaned.split()) >= 4 else ""


def _resolve_rewrite_target(question: str, fallback_role: str | None = None) -> tuple[str, str]:
    question_lower = (question or "").lower()
    fallback_lower = (fallback_role or "").lower()
    combined = f"{question_lower} {fallback_lower}".strip()

    if "data analyst" in combined or ("data" in combined and "analyst" in combined):
        return "Data Analyst", "data_analyst"
    if "frontend" in combined or "front-end" in combined or "front end" in combined:
        return "Frontend", "frontend"
    if "backend" in combined or "back-end" in combined or "back end" in combined:
        return "Backend", "backend"
    if "internship" in combined or "intern role" in combined or re.search(r"\bintern\b", combined):
        return "Internship", "internship"

    target_label = (fallback_role or "your target role").strip().title()
    return target_label, "general"


def _rewrite_resume_bullet(
    raw_bullet: str,
    question: str,
    role: str,
    matched_skills: list[str] | None = None,
    missing_skills: list[str] | None = None,
    resume_audit: dict | None = None,
) -> str:
    clean = re.sub(r"^[\-\*\u2022]+\s*", "", (raw_bullet or "").strip())
    clean = re.sub(r"\s+", " ", clean).strip().rstrip(".")
    if len(clean.split()) < 4:
        return (
            "Paste the rough bullet after a colon so I can rewrite it.\n\n"
            "Example:\nRewrite this resume bullet: Built a career guidance web app using React and FastAPI for students."
        )

    base_phrase = re.sub(
        r"(?i)^(built|developed|created|designed|implemented|delivered|made|worked on|led|engineered)\s+",
        "",
        clean,
    ).strip()
    if not base_phrase:
        base_phrase = clean

    target_label, target_track = _resolve_rewrite_target(question, role)
    rewrite_guide = ROLE_REWRITE_GUIDES.get(target_track, ROLE_REWRITE_GUIDES["general"])

    focus_keywords: list[str] = []
    for item in rewrite_guide.get("priority_keywords", []):
        if item not in focus_keywords:
            focus_keywords.append(item)
    for item in (matched_skills or [])[:2]:
        if item not in focus_keywords:
            focus_keywords.append(item)
    for item in (resume_audit or {}).get("missing_keywords", [])[:2]:
        if item not in focus_keywords:
            focus_keywords.append(item)
    for item in (missing_skills or [])[:1]:
        if item not in focus_keywords:
            focus_keywords.append(item)

    keyword_line = ""
    if focus_keywords:
        keyword_line = f"Try to keep or truthfully add keywords like {_format_short_list(focus_keywords, limit=3)} if they match the work you actually did.\n\n"

    version_blocks: list[str] = []
    for heading, template in rewrite_guide["versions"]:
        version_blocks.append(
            f"{heading}\n"
            f"{template.format(base_phrase=base_phrase, target_label=target_label)}"
        )
    joined_versions = "\n\n".join(version_blocks)
    return (
        f"Here are stronger resume-ready versions for {target_label} roles.\n\n"
        f"Original:\n- {clean}\n\n"
        f"{keyword_line}"
       f"{joined_versions}\n\n"
        "Make it even stronger by replacing the placeholder with a number like users, accuracy, response time, projects completed, or time saved."
    )


def generate_chat_response(
    question: str,
    profile,
    recommendation_bundle: dict | None = None,
    resume_audit: dict | None = None,
    bookmarks: list[models.Bookmark] | None = None,
) -> str:
    question_lower = question.lower()
    role = profile.desired_role or f"{profile.domain} {profile.mode}"
    skills = _format_short_list(profile.skills, limit=6, fallback="your current skills")
    jobs = (recommendation_bundle or {}).get("jobs", [])
    top_job = jobs[0] if jobs else None
    missing_skills = (recommendation_bundle or {}).get("missing_skills", [])
    matched_skills = (recommendation_bundle or {}).get("matched_skills", [])
    trending_skills = (recommendation_bundle or {}).get("trending_skills", [])
    roadmap = (recommendation_bundle or {}).get("roadmap")
    project_suggestions = (recommendation_bundle or {}).get("project_suggestions", [])
    best_bookmark = _pick_best_bookmark(bookmarks or [])

    if any(term in question_lower for term in ("rewrite", "resume bullet", "project bullet", "bullet point", "bullet")):
        bullet_text = _extract_resume_bullet_text(question)
        return _rewrite_resume_bullet(
            bullet_text,
            question,
            role,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            resume_audit=resume_audit,
        )

    if any(term in question_lower for term in ("resume", "ats", "summary", "cv")):
        if not resume_audit:
            return (
                f"I can help with resume coaching for {role.title()}, but I need resume content first. "
                "Upload your PDF on the Resume page so I can score it and suggest role-specific improvements."
            )

        return (
            f"Your current ATS score for {resume_audit['target_role'].title()} is {round(resume_audit['overall_score'])}/100.\n\n"
            f"Strong coverage: {_format_short_list(resume_audit.get('matched_keywords'), fallback='none yet')}.\n"
            f"Missing market keywords: {_format_short_list(resume_audit.get('missing_keywords'), fallback='no major gaps')}.\n"
            f"Best next fixes: {_format_short_list(resume_audit.get('improvement_tips'), limit=2)}.\n\n"
            f"Suggested summary:\n{resume_audit['suggested_summary']}"
        )

    if any(term in question_lower for term in ("skill", "learn", "gap", "missing", "improve")):
        first_stage = roadmap["stages"][0] if roadmap and roadmap.get("stages") else None
        roadmap_line = ""
        if first_stage:
            roadmap_line = f"Your first roadmap stage is {first_stage['days']}: {_format_short_list(first_stage['focus'], limit=4)}.\n"
        project_line = f"Best project to make this visible: {project_suggestions[0]['title']}." if project_suggestions else ""
        return (
            f"For {role.title()}, your highest-impact skills to focus on next are {_format_short_list(missing_skills)}.\n\n"
            f"Skills you already have working for you: {_format_short_list(matched_skills)}.\n"
            f"Skills showing up repeatedly in the market: {_format_short_list(trending_skills)}.\n"
            f"{roadmap_line}"
            f"{project_line}"
        ).strip()

    if any(term in question_lower for term in ("interview", "prepare", "question", "hr round", "technical round")):
        interview_pack = generate_interview_pack(role, profile.skills or [], profile.experience_level)
        return (
            f"For {role.title()}, prepare around these technical areas: {_format_short_list(interview_pack['technical_questions'], limit=2)}.\n"
            f"HR focus: {_format_short_list(interview_pack['hr_questions'], limit=2)}.\n"
            f"Preparation tips: {_format_short_list(interview_pack['preparation_tips'], limit=3)}.\n\n"
            f"Use your strongest project to explain the problem, stack, decisions, and measurable outcome end to end."
        )

    if any(term in question_lower for term in ("bookmark", "saved job", "saved jobs", "best job", "best fit")):
        if not best_bookmark:
            if top_job:
                return (
                    f"You have not saved any jobs yet. Right now the best live match looks like {top_job['job_title']} at "
                    f"{top_job.get('company_name') or 'the top-ranked company'} with a readiness score of {round(top_job['job_readiness_score'])}/100.\n\n"
                    "Save 2-3 strong matches first, then I can help compare them."
                )
            return "You have not saved any jobs yet. Save a few roles from Recommendations and I can help compare the best fit."

        return (
            f"Your strongest saved job right now is {best_bookmark.job_title} at {best_bookmark.company_name or 'the saved company'}.\n"
            f"Readiness score: {round(best_bookmark.readiness_score)}. AI match score: {round(best_bookmark.ai_score)}. Current status: {best_bookmark.status}.\n\n"
            "If you want to move faster, tailor your resume toward this one role and prepare interview stories that match its most relevant skills."
        )

    if any(term in question_lower for term in ("why am i not", "why not", "not matching", "why")):
        audit_line = ""
        if resume_audit:
            audit_line = (
                f"ATS gaps from your resume audit: "
                f"{_format_short_list(resume_audit.get('missing_keywords'), fallback='no major ATS gaps')}.\n"
            )
        return (
            f"The biggest reasons you are not matching {role.title()} roles more strongly are usually missing keywords and missing proof.\n\n"
            f"Top skill gaps from your recommendations: {_format_short_list(missing_skills)}.\n"
            f"{audit_line}"
            "Next move: add one project or experience bullet that proves one of those missing skills instead of only listing it."
        )

    if any(term in question_lower for term in ("career", "suits me", "role", "target")):
        if top_job:
            return (
                f"Based on your {profile.domain} focus, {profile.experience_level} level, and skills in {skills}, "
                f"your current strongest direction is {role.title()}.\n\n"
                f"Top live match: {top_job['job_title']} at {top_job.get('company_name') or 'a top company'} "
                f"with readiness {round(top_job['job_readiness_score'])}/100.\n"
                f"Why it fits: matched skills in {_format_short_list(top_job.get('matched_skills'), fallback='your current stack')}.\n"
                f"To improve faster, close gaps in {_format_short_list(top_job.get('missing_skills'))}."
            )
        return (
            f"Based on your {profile.domain} focus, {profile.experience_level} level, and skills in {skills}, "
            f"a strong next step is targeting {role.title()} opportunities and building one portfolio project around your missing skills."
        )

    next_project = project_suggestions[0]["title"] if project_suggestions else "one focused portfolio project"
    return (
        f"Your next best move is to keep targeting {role.title()}, strengthen {_format_short_list(missing_skills)}, "
        f"and turn that work into {next_project}.\n\n"
        f"If you want, ask me about resume fixes, interview prep, skill priorities, or which saved job is your best fit."
    )


# ---------------------------------------------------------------------
# Root
# ---------------------------------------------------------------------
@app.get("/")
def root():
    return {"message": "AI Smart Career Guidance backend is running."}


# ---------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------
@app.post("/auth/signup", response_model=schemas.AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered.")

    user = models.User(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": user.email})
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.post("/auth/login", response_model=schemas.AuthResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password.")

    token = create_access_token({"sub": user.email})
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.patch("/auth/profile", response_model=schemas.UserOut)
def update_user_profile(
    payload: schemas.UserNameUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.full_name = payload.full_name.strip()
    db.commit()
    db.refresh(current_user)
    return current_user


@app.post("/auth/replace-account", response_model=schemas.AuthResponse)
def replace_account(payload: schemas.UserReplaceRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.email, payload.current_password)
    if not user:
        existing = db.query(models.User).filter(models.User.email == payload.email).first()
        if existing:
            raise HTTPException(status_code=401, detail="Current password is incorrect.")
        raise HTTPException(status_code=404, detail="No account found for this email.")

    db.delete(user)
    db.flush()

    recreated_user = models.User(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=get_password_hash(payload.new_password),
    )
    db.add(recreated_user)
    db.commit()
    db.refresh(recreated_user)

    token = create_access_token({"sub": recreated_user.email})
    return {"access_token": token, "token_type": "bearer", "user": recreated_user}


# ---------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------
@app.post("/profile/create", response_model=schemas.ProfileOut)
def create_or_update_profile(
    payload: schemas.ProfileCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(models.Profile).filter(models.Profile.user_id == current_user.id).first()
    skills = normalize_skills(payload.skills)

    if profile:
        profile.skills = skills
        profile.domain = payload.domain
        profile.location = payload.location
        profile.years_of_experience = payload.years_of_experience
        profile.experience_level = payload.experience_level
        profile.mode = payload.mode
        profile.desired_role = payload.desired_role
        profile.degree = payload.degree
        profile.specialization = payload.specialization
        profile.domicile_state = payload.domicile_state
        profile.gender = payload.gender
        profile.reservation_category = payload.reservation_category
        profile.age = payload.age
        if payload.resume_text is not None:
            profile.resume_text = payload.resume_text
    else:
        profile = models.Profile(
            user_id=current_user.id,
            skills=skills,
            domain=payload.domain,
            location=payload.location,
            years_of_experience=payload.years_of_experience,
            experience_level=payload.experience_level,
            mode=payload.mode,
            desired_role=payload.desired_role,
            resume_text=payload.resume_text,
            degree=payload.degree,
            specialization=payload.specialization,
            domicile_state=payload.domicile_state,
            gender=payload.gender,
            reservation_category=payload.reservation_category,
            age=payload.age,
        )
        db.add(profile)

    db.commit()
    db.refresh(profile)
    return profile


@app.get("/profile/view", response_model=schemas.ProfileOut)
def view_profile(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_profile_or_404(db, current_user.id)
    
    from datetime import datetime, timedelta
    today = datetime.utcnow().date()
    today_str = today.isoformat()
    
    # Check week start (Monday)
    current_week_start = today - timedelta(days=today.weekday())
    current_week_start_str = current_week_start.isoformat()
    
    if profile.week_start_date != current_week_start_str:
        profile.weekly_applications = 0
        profile.weekly_mock_interviews = 0
        profile.week_start_date = current_week_start_str
        
    # Check streak
    if profile.last_active_date:
        last_active = datetime.strptime(profile.last_active_date, "%Y-%m-%d").date()
        if last_active == today - timedelta(days=1):
            profile.current_streak += 1
            if profile.current_streak > profile.highest_streak:
                profile.highest_streak = profile.current_streak
        elif last_active < today - timedelta(days=1):
            profile.current_streak = 1
    else:
        profile.current_streak = 1
        
    if profile.last_active_date != today_str:
        profile.last_active_date = today_str
        
    db.commit()
    db.refresh(profile)
    
    return profile


# ---------------------------------------------------------------------
# Resume Upload
# ---------------------------------------------------------------------
@app.post("/resume/upload", response_model=schemas.ResumeUploadResponse)
async def upload_resume(
    file: UploadFile | None = File(default=None),
    resume: UploadFile | None = File(default=None),
    linkedin_pdf: UploadFile | None = File(default=None),
    certificates: list[UploadFile] | None = File(default=None),
    auto_fill: bool = Query(default=True),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if resume is None and file is None:
        raise HTTPException(
            status_code=400,
            detail="Upload a valid resume PDF to build your profile. LinkedIn PDFs or certificates alone cannot be analyzed as a resume.",
        )

    uploads: list[tuple[str, UploadFile | None]] = [
        ("resume", resume or file),
        ("linkedin", linkedin_pdf),
    ]
    uploads.extend(("certificate", item) for item in (certificates or []))

    valid_uploads = [(document_type, upload) for document_type, upload in uploads if upload is not None]
    if not valid_uploads:
        raise HTTPException(status_code=400, detail="Upload at least one PDF: resume, LinkedIn PDF, or certificate.")

    document_payloads: list[dict] = []
    for document_type, upload in valid_uploads:
        if not upload.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported for resume, LinkedIn, and certificate uploads.")
        content = await upload.read()
        document_payloads.append(
            {
                "document_type": document_type,
                "filename": upload.filename,
                "bytes": content,
            }
        )

    analysis = analyze_documents(document_payloads)
    profile = db.query(models.Profile).filter(models.Profile.user_id == current_user.id).first()
    merged_skills = sorted(set((profile.skills or []) if profile else []) | set(analysis["skills"]))

    audit_profile = SimpleNamespace(
        skills=merged_skills or analysis["skills"],
        domain=(profile.domain if profile else "") or analysis["suggested_domain"],
        location=profile.location if profile else "",
        years_of_experience=max(profile.years_of_experience if profile else 0.0, analysis["years_of_experience"]),
        experience_level=profile.experience_level if profile else analysis["experience_level"],
        mode=profile.mode if profile else "internship",
        desired_role=(profile.desired_role if profile else "") or analysis["target_role"],
        resume_text=analysis["text"][:12000],
        full_name=current_user.full_name,
    )
    resume_audit = await build_resume_audit_payload(audit_profile)

    target_role_for_fit = (profile.desired_role if profile else "") or analysis["target_role"]
    role_tokens = _tokenize_resume_role(target_role_for_fit) if target_role_for_fit else []

    enriched_documents = []
    for doc in analysis["documents"]:
        doc_skills = doc.get("extracted_skills", [])
        if target_role_for_fit:
            normalized_skills = normalize_skills(doc_skills)
            matched_tokens = []
            for token in role_tokens:
                if any(token in skill for skill in normalized_skills):
                    matched_tokens.append(token)
            
            fit_score = round(5 + ((len(matched_tokens) / max(len(role_tokens), 1)) * 95), 2) if role_tokens else 5.0
            
            doc["fit_check"] = {
                "score": min(fit_score, 100.0),
                "matched_tokens": matched_tokens
            }
        enriched_documents.append(doc)

    auto_filled_profile = {
        "skills": analysis["skills"],
        "tools": analysis["tools"],
        "projects": analysis["projects"],
        "experience_highlights": analysis["experience_highlights"],
        "certificates": analysis["certificates"],
        "domain": (profile.domain if profile else "") or analysis["suggested_domain"],
        "location": profile.location if profile else "",
        "years_of_experience": max(profile.years_of_experience if profile else 0.0, analysis["years_of_experience"]),
        "experience_level": profile.experience_level if profile else analysis["experience_level"],
        "mode": profile.mode if profile else "internship",
        "desired_role": (profile.desired_role if profile else "") or analysis["target_role"],
        "resume_text": analysis["text"][:12000],
    }

    if profile and auto_fill:
        profile.skills = merged_skills
        profile.resume_text = analysis["text"][:12000]
        profile.years_of_experience = max(float(profile.years_of_experience or 0.0), float(analysis["years_of_experience"]))
        if not (profile.domain or "").strip() and analysis["suggested_domain"]:
            profile.domain = analysis["suggested_domain"]
        if not (profile.desired_role or "").strip() and analysis["target_role"]:
            profile.desired_role = analysis["target_role"]
        db.commit()

    return {
        "extracted_text_preview": analysis["text"][:1200],
        "extracted_skills": analysis["skills"],
        "auto_filled_profile": auto_filled_profile,
        "structured_profile": {
            "skills": analysis["skills"],
            "tools": analysis["tools"],
            "projects": analysis["projects"],
            "experience_highlights": analysis["experience_highlights"],
            "certificates": analysis["certificates"],
            "years_of_experience": analysis["years_of_experience"],
            "experience_level": analysis["experience_level"],
            "suggested_domain": analysis["suggested_domain"],
            "source_documents": [item["filename"] for item in analysis["documents"]],
        },
        "documents": enriched_documents,
        "resume_audit": resume_audit,
    }


@app.get("/resume/audit", response_model=schemas.ResumeAuditResponse)
async def resume_audit(
    role: str | None = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    if not (profile.resume_text or profile.skills):
        raise HTTPException(status_code=400, detail="Upload a resume first to generate an ATS audit.")

    return await build_resume_audit_payload(profile, role)


# ---------------------------------------------------------------------
# Normal Job Recommendations
# ---------------------------------------------------------------------
@app.get("/recommend/jobs", response_model=schemas.RecommendationResponse)
async def recommend_jobs(
    query: str | None = None,
    location: str | None = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    return await build_recommendation_bundle(profile, "job", query, location=location)


@app.get("/recommend/internships", response_model=schemas.RecommendationResponse)
async def recommend_internships(
    query: str | None = None,
    location: str | None = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    return await build_recommendation_bundle(profile, "internship", query, location=location)


# ---------------------------------------------------------------------
# Semantic Recommendations (FAISS + SentenceTransformer)
# ---------------------------------------------------------------------
@app.get("/recommend/semantic-jobs", response_model=schemas.SemanticRecommendResponse)
async def recommend_semantic_jobs(
    top_k: int = Query(20, ge=1, le=100),
    location: Optional[str] = Query(None),
    remote_only: bool = Query(False),
    min_match: float = Query(0.3, ge=0.0, le=1.0),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)

    user_id = str(current_user.id)
    cache_key = f"semantic:{user_id}:{top_k}:{location}:{remote_only}:{min_match}"

    if redis_client:
        cached = redis_client.get(cache_key)
        if cached:
            return schemas.SemanticRecommendResponse.model_validate_json(cached)

    user_text = ", ".join(profile.skills or [])
    jobs = app.state.recommender.recommend(
        user_text=user_text,
        top_k=top_k,
        location=location,
        remote_only=remote_only,
        user_skills=profile.skills or [],
    )

    filtered_jobs = []
    for job in jobs:
        score = job.get("match_score", 0.0)
        if score >= min_match:
            filtered_jobs.append(job)

    response = schemas.SemanticRecommendResponse(
        user_id=user_id,
        total=len(filtered_jobs),
        jobs=filtered_jobs,
        generated_at=time.time(),
    )

    if redis_client:
        redis_client.setex(cache_key, 600, response.model_dump_json())

    return response


# ---------------------------------------------------------------------
# Feedback
# ---------------------------------------------------------------------
@app.post("/feedback")
async def record_feedback(
    event: schemas.FeedbackEvent,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.add(models.RecommendationInteraction(
        user_id=current_user.id,
        job_id=event.job_id,
        action=event.action,
    ))
    db.commit()

    return {"status": "ok"}


# ---------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------
def _build_dashboard_skill_evidence(jobs: list[dict]) -> dict[str, dict]:
    evidence: dict[str, list[dict]] = {}
    for job in jobs:
        for skill in normalize_skills(job.get("missing_skills") or []):
            evidence.setdefault(skill, []).append({
                "job_title": job.get("job_title") or "Recommended role",
                "company_name": job.get("company_name") or "Company not listed",
                "location": job.get("location") or "Location not listed",
            })

    analyzed_count = len(jobs)
    return {
        skill: {
            "listing_count": len(listings),
            "listings_analyzed": analyzed_count,
            "listings": listings[:5],
        }
        for skill, listings in evidence.items()
    }


@app.get("/dashboard/skills", response_model=schemas.DashboardResponse)
async def skill_dashboard(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    bundle = await build_recommendation_bundle(profile, profile.mode)
    return {
        "matched_skills": bundle["matched_skills"],
        "missing_skills": bundle["missing_skills"],
        "trending_skills": bundle["trending_skills"],
        "gap_chart": bundle["gap_chart"],
        "family_gaps": bundle.get("family_gaps", []),
        "quick_win_skills": bundle.get("quick_win_skills", []),
        "micro_gap_summary": bundle.get("micro_gap_summary", {}),
        "skill_dna_profiles": bundle.get("skill_dna_profiles", []),
        "analyzed_listing_count": len(bundle.get("jobs", [])),
        "skill_evidence": _build_dashboard_skill_evidence(bundle.get("jobs", [])),
    }


# ---------------------------------------------------------------------
# Roadmap
# ---------------------------------------------------------------------
@app.get("/career/learning")
def career_learning(
    role: str = Query(..., min_length=2, max_length=120),
    domain: str = Query("", max_length=120),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Skills, free courses and certificates for the role the person is targeting."""
    family = career_content.role_family(role, domain)
    try:
        items = catalog_store.learning_for_family(db, family)
    except Exception:
        items = None
    content = career_content.get_role_learning(role, domain, items=items or None)
    if not content["role"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Choose a role to see its learning path.")
    return content


@app.get("/roadmap/generate", response_model=schemas.RoadmapResponse)
async def roadmap(
    role: str | None = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    bundle = await build_recommendation_bundle(profile, profile.mode, role, include_roadmap=True)
    return bundle["roadmap"]


# Helper to get or create roadmap progress
def get_or_create_progress(db: Session, user_id: int) -> models.UserRoadmapProgress:
    progress = db.query(models.UserRoadmapProgress).filter(models.UserRoadmapProgress.user_id == user_id).first()
    if not progress:
        progress = models.UserRoadmapProgress(
            user_id=user_id,
            completed_milestones=[],
            projects={},
            learning_resources={},
            weekly_goals=[
                {
                    "week": 1,
                    "goals": [
                        {"id": "w1-1", "title": "Review core documentation and roadmap focus areas", "type": "learning", "done": False},
                        {"id": "w1-2", "title": "Initialize a GitHub repository for your practice portfolio", "type": "coding", "done": False},
                        {"id": "w1-3", "title": "Update your resume summary with target role keywords", "type": "resume", "done": False},
                        {"id": "w1-4", "title": "Rehearse 3 behavioral/HR questions", "type": "interview", "done": False},
                        {"id": "w1-5", "title": "Commit your first learning script to GitHub", "type": "github", "done": False}
                    ]
                },
                {
                    "week": 2,
                    "goals": [
                        {"id": "w2-1", "title": "Complete introductory courses/videos for missing skills", "type": "learning", "done": False},
                        {"id": "w2-2", "title": "Implement basic CRUD routing logic or component structure", "type": "coding", "done": False},
                        {"id": "w2-3", "title": "Add technical skill tags to your resume profile draft", "type": "resume", "done": False},
                        {"id": "w2-4", "title": "Rehearse 3 technical coding challenge questions", "type": "interview", "done": False},
                        {"id": "w2-5", "title": "Push project structure and dependencies to GitHub", "type": "github", "done": False}
                    ]
                }
            ],
            achievements=[],
            interview_practice={
                "technical_score": 0.0,
                "hr_score": 0.0,
                "confidence_score": 0.0,
                "response_time": 0.0,
                "questions_count": 0,
                "correct_count": 0,
                "history": []
            },
            daily_mentor={},
            learning_streak=0,
            last_active_date=None
        )
        db.add(progress)
        db.commit()
        db.refresh(progress)
    return progress

def check_achievements(progress: models.UserRoadmapProgress, db: Session):
    badges = set(progress.achievements or [])
    if len(progress.completed_milestones) >= 1:
        badges.add("First Milestone")
    if any(p.get("status") == "Completed" for p in progress.projects.values()):
        badges.add("First Project")
    if len(progress.completed_milestones) >= 5:
        badges.add("Roadmap Completed")
    if sum(1 for p in progress.projects.values() if p.get("status") == "Completed") >= 2:
        badges.add("Portfolio Ready")
    
    practice = progress.interview_practice or {}
    if practice.get("technical_score", 0.0) >= 80 or practice.get("hr_score", 0.0) >= 80:
        badges.add("Interview Ready")
        
    profile = db.query(models.Profile).filter(models.Profile.user_id == progress.user_id).first()
    if profile:
        badges.add("Resume Improved")
        if profile.years_of_experience > 0:
            badges.add("Portfolio Ready")
            
    progress.achievements = list(badges)
    db.commit()

@app.get("/roadmap/progress", response_model=schemas.RoadmapProgressOut)
def get_roadmap_progress(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    return progress

@app.post("/roadmap/update-milestone", response_model=schemas.RoadmapProgressOut)
def update_milestone(
    payload: schemas.MilestoneUpdatePayload,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    cm = set(progress.completed_milestones or [])
    if payload.completed:
        cm.add(payload.step_id)
    else:
        cm.discard(payload.step_id)
    progress.completed_milestones = list(cm)
    db.commit()
    check_achievements(progress, db)
    return progress

@app.post("/roadmap/update-project", response_model=schemas.RoadmapProgressOut)
def update_project(
    payload: schemas.ProjectUpdatePayload,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    projects_dict = dict(progress.projects or {})
    projects_dict[payload.project_id] = {
        "status": payload.status,
        "repo": payload.repo or "",
        "demo": payload.demo or "",
        "notes": payload.notes or "",
        "completed_date": payload.completed_date or ""
    }
    progress.projects = projects_dict
    db.commit()
    check_achievements(progress, db)
    return progress

@app.post("/roadmap/update-resource", response_model=schemas.RoadmapProgressOut)
def update_resource(
    payload: schemas.ResourceUpdatePayload,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    resources_dict = dict(progress.learning_resources or {})
    resources_dict[payload.resource_id] = {
        "started_date": payload.started_date or "",
        "completed_date": payload.completed_date or "",
        "time_spent": payload.time_spent,
        "percent": payload.percent
    }
    progress.learning_resources = resources_dict
    if payload.percent >= 100:
        progress.learning_streak += 1
    db.commit()
    check_achievements(progress, db)
    return progress


@app.post("/roadmap/update-weekly-goals", response_model=schemas.RoadmapProgressOut)
def update_weekly_goals(
    payload: list,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    progress.weekly_goals = payload
    db.commit()
    return progress


@app.post("/roadmap/save-practice", response_model=schemas.RoadmapProgressOut)
def save_practice(
    payload: schemas.PracticeSavePayload,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    practice = dict(progress.interview_practice or {})
    if payload.technical_score > 0:
        practice["technical_score"] = payload.technical_score
    if payload.hr_score > 0:
        practice["hr_score"] = payload.hr_score
    if payload.confidence_score > 0:
        practice["confidence_score"] = payload.confidence_score
    if payload.response_time > 0:
        practice["response_time"] = payload.response_time
    practice["questions_count"] = practice.get("questions_count", 0) + payload.questions_count
    practice["correct_count"] = practice.get("correct_count", 0) + payload.correct_count
    
    history = list(practice.get("history", []))
    history.append({
        "timestamp": datetime.utcnow().isoformat(),
        "technical_score": payload.technical_score,
        "hr_score": payload.hr_score,
        "confidence_score": payload.confidence_score,
        "response_time": payload.response_time
    })
    practice["history"] = history
    progress.interview_practice = practice
    db.commit()
    check_achievements(progress, db)
    return progress

@app.get("/roadmap/analytics")
def get_roadmap_analytics(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    return progress.interview_practice or {}

@app.get("/roadmap/achievements", response_model=schemas.AchievementOut)
def get_roadmap_achievements(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    return schemas.AchievementOut(badges=progress.achievements or [])

@app.get("/roadmap/company-recommendations", response_model=list[schemas.CompanyReadinessOut])
async def company_recommendations(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Companies that are actually hiring for this role right now.

    Read from the same job boards the openings panel uses. Nothing here is
    invented: no made-up employers, no guessed salaries, no fixed match scores.
    If the boards return nothing for the role, the list is empty and the page
    says so.
    """
    profile = db.query(models.Profile).filter(models.Profile.user_id == current_user.id).first()
    role = (profile.desired_role if profile else "") or ""
    if not role.strip():
        return []

    try:
        feed = await live_jobs.openings_for_role(role, limit=24)
    except Exception:
        logger.exception("Could not read the job boards for company readiness")
        return []

    by_company: dict[str, list[dict]] = {}
    for job in feed.get("jobs") or []:
        name = (job.get("company") or "").strip()
        if name:
            by_company.setdefault(name, []).append(job)

    ranked = sorted(
        by_company.items(),
        key=lambda item: -max(float(job.get("score") or 0) for job in item[1]),
    )[:4]

    out: list[schemas.CompanyReadinessOut] = []
    for company, jobs in ranked:
        top = max(jobs, key=lambda job: float(job.get("score") or 0))
        out.append(
            schemas.CompanyReadinessOut(
                company_name=company,
                match_percentage=round(float(top.get("score") or 0) * 100, 1),
                required_skills=[s for s in (top.get("matched_on") or [])][:6],
                missing_skills=[],
                expected_salary="Not listed on the job board",
                hiring_trend=f"{len(jobs)} open role{'s' if len(jobs) != 1 else ''} right now",
                learning_priority="",
                sample_url=top.get("url"),
                sample_title=top.get("title"),
            )
        )
    return out

@app.get("/roadmap/mentor-suggestion", response_model=schemas.DailyMentorOut)
def daily_mentor_suggestion(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    from datetime import date
    today_str = date.today().isoformat()
    
    if progress.daily_mentor and progress.daily_mentor.get("date") == today_str:
        return schemas.DailyMentorOut(**progress.daily_mentor)
        
    suggestions = [
        "Deploy your latest project on Vercel/Render and put the live URL in your resume.",
        "Practice 5 database schema and indexing interview questions today.",
        "Refactor one of your older GitHub repositories to improve folder structure and documentation.",
        "Improve your LinkedIn profile headline to exactly match your target role.",
        "Complete a mock interview rehearsal for behavioral questions.",
        "Review missing skill keywords and add them to your practice notes.",
        "Write unit tests for your project APIs to show qa awareness.",
        "Containerize your backend application using Docker to boost DevOps readiness."
    ]
    import hashlib
    hash_val = int(hashlib.md5(f"{progress.user_id}-{today_str}".encode()).hexdigest(), 16)
    suggestion = suggestions[hash_val % len(suggestions)]
    
    mentor_data = {
        "date": today_str,
        "suggestion": suggestion
    }
    progress.daily_mentor = mentor_data
    db.commit()
    return schemas.DailyMentorOut(**mentor_data)

@app.post("/roadmap/export", response_model=schemas.RoadmapExportResponse)
def export_roadmap(
    payload: schemas.RoadmapExportPayload,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = get_or_create_progress(db, current_user.id)
    fmt = payload.format
    content = ""
    if fmt == "markdown":
        content = f"# Career Roadmap Progress - {current_user.email}\n\n"
        content += f"## Summary\n"
        content += f"- Completed Milestones: {len(progress.completed_milestones)}\n"
        content += f"- Achievements Unlocked: {len(progress.achievements)}\n\n"
        content += f"## Milestones Completion Status\n"
        for cm in progress.completed_milestones:
            content += f"- [x] {cm}\n"
    elif fmt == "checklist":
        content = "ROADMAP TASK CHECKLIST\n\n"
        for cm in progress.completed_milestones:
            content += f"[X] {cm}\n"
    elif fmt == "csv":
        content = "Type,ID,Status,CompletedDate\n"
        for cm in progress.completed_milestones:
            content += f"Milestone,{cm},Completed,\n"
        for pid, pdata in progress.projects.items():
            content += f"Project,{pid},{pdata.get('status')},{pdata.get('completed_date')}\n"
    else: # pdf or general fallback
        content = f"PDF-EXPORT: Career Roadmap Progress for user {current_user.email}.\nCompleted items count: {len(progress.completed_milestones)}"
        
    return schemas.RoadmapExportResponse(format=fmt, content=content)

async def _fetch_github_project_context(repository_url: str) -> dict:
    parsed = urlparse(repository_url)
    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) < 2 or parsed.netloc.lower().replace("www.", "") != "github.com":
        raise HTTPException(status_code=400, detail="Enter a valid GitHub repository URL.")

    owner, repo = parts[0], parts[1].removesuffix(".git")
    api_url = f"https://api.github.com/repos/{owner}/{repo}"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "NextStep-AI"}

    try:
        async with httpx.AsyncClient(timeout=15.0, headers=headers, follow_redirects=True) as http:
            response = await http.get(api_url)
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="GitHub repository was not found or is private.")
            response.raise_for_status()
            repository = response.json()

            readme_text = ""
            readme_response = await http.get(f"{api_url}/readme", headers={**headers, "Accept": "application/vnd.github.raw+json"})
            if readme_response.is_success:
                readme_text = readme_response.text[:12000]

            languages_response = await http.get(f"{api_url}/languages")
            languages = list((languages_response.json() if languages_response.is_success else {}).keys())

            tree_response = await http.get(
                f"{api_url}/git/trees/{repository.get('default_branch', 'main')}?recursive=1"
            )
            paths = []
            if tree_response.is_success:
                paths = [item.get("path", "") for item in tree_response.json().get("tree", []) if item.get("type") == "blob"][:180]

            preferred_names = {"package.json", "requirements.txt", "pyproject.toml", "dockerfile", "main.py", "app.py", "readme.md"}
            key_paths = [path for path in paths if path.lower().split("/")[-1] in preferred_names][:6]
            key_files = {}
            for path in key_paths:
                raw_response = await http.get(
                    f"https://raw.githubusercontent.com/{owner}/{repo}/{repository.get('default_branch', 'main')}/{path}"
                )
                if raw_response.is_success:
                    key_files[path] = raw_response.text[:8000]
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("GitHub repository fetch failed: %s", exc)
        raise HTTPException(status_code=502, detail="GitHub could not be reached right now.") from exc

    return {
        "name": repository.get("full_name"),
        "description": repository.get("description") or "",
        "default_branch": repository.get("default_branch"),
        "stars": repository.get("stargazers_count", 0),
        "forks": repository.get("forks_count", 0),
        "open_issues": repository.get("open_issues_count", 0),
        "updated_at": repository.get("updated_at"),
        "languages": languages,
        "files": paths,
        "readme": readme_text,
        "key_files": key_files,
    }


def _fallback_project_analysis(context: dict) -> schemas.ProjectAnalysisResponse:
    files = {str(path).lower() for path in context.get("files", [])}
    readme = context.get("readme", "").strip()
    has_tests = any("test" in path or "spec" in path for path in files)
    has_docs = bool(readme)
    has_deployment = any(name in files for name in {"dockerfile", "docker-compose.yml", "vercel.json", "render.yaml"})
    return schemas.ProjectAnalysisResponse(
        architecture="Good" if len(files) >= 8 else "Needs Improvement",
        code_quality="Good" if has_tests else "Needs Improvement",
        documentation="Good" if has_docs else "Needs Improvement",
        portfolio_value="Strong" if context.get("description") and len(files) >= 8 else "Developing",
        resume_impact="Good" if context.get("languages") else "Needs Improvement",
        deployment="Good" if has_deployment else "Needs Improvement",
        suggestions=[
            "Add a clear README.md with setup steps, architecture, and a short demo explanation." if not has_docs else "Keep the README focused on outcomes, architecture decisions, and screenshots.",
            "Add automated tests so the repository demonstrates code quality." if not has_tests else "Document how to run the existing tests and include coverage for the core workflow.",
            "Add a deployment configuration or live demo link." if not has_deployment else "Document the deployment process and required environment variables.",
        ],
    )


@app.post("/roadmap/analyze-project", response_model=schemas.ProjectAnalysisResponse)
async def analyze_project(
    payload: schemas.ProjectUpdatePayload,
    current_user: models.User = Depends(get_current_user)
):
    repository_url = (payload.repo or "").strip()
    if not repository_url:
        raise HTTPException(status_code=400, detail="Add a GitHub repository link before analyzing the project.")
    context = await _fetch_github_project_context(repository_url)
    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key:
        logger.warning("OPENAI_API_KEY is not configured; returning repository-grounded evaluation.")
        return _fallback_project_analysis(context)

    system_prompt = (
        "You are a senior software engineer reviewing a real GitHub repository for a career portfolio. "
        "Use only the supplied repository evidence. Return JSON only with exactly these keys: "
        "architecture, code_quality, documentation, portfolio_value, resume_impact, deployment, suggestions. "
        "Each rating must be one of: Outstanding, Strong, Good, Needs Improvement. "
        "Suggestions must be an array of 3 to 5 concrete, evidence-based actions."
    )
    user_prompt = json.dumps({
        "repository": context,
        "candidate_notes": payload.notes or "",
        "live_demo": payload.demo or "",
        "project_status": payload.status,
    }, ensure_ascii=True)

    try:
        from openai import OpenAI
        model = _get_openai_chat_model()

        def _run_project_review() -> str:
            client = OpenAI(api_key=api_key, timeout=45.0)
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
            )
            return (response.choices[0].message.content or "").strip()

        parsed = json.loads(clean_json_response(await asyncio.to_thread(_run_project_review)))
        return schemas.ProjectAnalysisResponse.model_validate(parsed)
    except Exception as exc:
        logger.exception("AI project evaluation failed; using repository-grounded fallback: %s", exc)
        return _fallback_project_analysis(context)



# ---------------------------------------------------------------------
# Bookmarking
# ---------------------------------------------------------------------
@app.post("/bookmark/save", response_model=schemas.BookmarkOut)
def save_bookmark(
    payload: schemas.BookmarkCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bookmark = (
        db.query(models.Bookmark)
        .filter(
            models.Bookmark.user_id == current_user.id,
            models.Bookmark.external_job_id == payload.external_job_id,
        )
        .first()
    )

    if bookmark:
        bookmark.job_title = payload.job_title
        bookmark.company_name = payload.company_name
        bookmark.location = payload.location
        bookmark.employment_type = payload.employment_type
        bookmark.posted_date = payload.posted_date
        bookmark.apply_link = payload.apply_link
        bookmark.description = payload.description
        bookmark.ai_score = payload.ai_score
        bookmark.readiness_score = payload.readiness_score
        bookmark.is_potential_scam = payload.is_potential_scam
        bookmark.scam_reasons = payload.scam_reasons
        bookmark.raw_job = payload.raw_job
    else:
        bookmark = models.Bookmark(
            user_id=current_user.id,
            external_job_id=payload.external_job_id,
            job_title=payload.job_title,
            company_name=payload.company_name,
            location=payload.location,
            employment_type=payload.employment_type,
            posted_date=payload.posted_date,
            apply_link=payload.apply_link,
            description=payload.description,
            ai_score=payload.ai_score,
            readiness_score=payload.readiness_score,
            is_potential_scam=payload.is_potential_scam,
            scam_reasons=payload.scam_reasons,
            raw_job=payload.raw_job,
        )
        db.add(bookmark)

    db.commit()
    db.refresh(bookmark)
    return bookmark


@app.get("/bookmark/list", response_model=list[schemas.BookmarkOut])
def list_bookmarks(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.Bookmark)
        .filter(models.Bookmark.user_id == current_user.id)
        .order_by(models.Bookmark.updated_at.desc())
        .all()
    )


@app.post("/tracker/update-status", response_model=schemas.BookmarkOut)
def update_tracker_status(
    payload: schemas.TrackerUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bookmark = (
        db.query(models.Bookmark)
        .filter(
            models.Bookmark.user_id == current_user.id,
            models.Bookmark.id == payload.bookmark_id,
        )
        .first()
    )
    if not bookmark:
        raise HTTPException(status_code=404, detail="Tracked job not found.")

    bookmark.status = payload.status
    db.commit()
    db.refresh(bookmark)
    return bookmark


@app.post("/tracker/save", response_model=schemas.TrackerSaveOut, status_code=status.HTTP_201_CREATED)
def save_job_to_tracker(
    payload: schemas.TrackerSave,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    normalized_job_id = str(payload.job_id).strip()
    if not normalized_job_id:
        raise HTTPException(status_code=400, detail="job_id is required.")

    tracked_job = (
        db.query(models.TrackedJob)
        .filter(
            models.TrackedJob.user_id == current_user.id,
            models.TrackedJob.job_id == normalized_job_id,
        )
        .first()
    )

    if tracked_job:
        tracked_job.raw_job = payload.job or {}
    else:
        tracked_job = models.TrackedJob(
            user_id=current_user.id,
            job_id=normalized_job_id,
            raw_job=payload.job or {},
        )
        db.add(tracked_job)

    db.commit()
    db.refresh(tracked_job)
    return tracked_job


# ---------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------
@app.get("/notifications/subscribe")
def subscribe_notifications(
    email: str,
    frequency: str = Query(default="daily", pattern="^(daily|weekly)$"),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    subscription = upsert_subscription(db, current_user.id, email, frequency)
    return {
        "message": "Notification subscription saved.",
        "subscription": {
            "email": subscription.email,
            "frequency": subscription.frequency,
            "active": subscription.active,
        },
    }


# ---------------------------------------------------------------------
# Interview Pack
# ---------------------------------------------------------------------
@app.post("/chatbot/ask", response_model=schemas.ChatbotResponse)
async def chatbot_ask(
    payload: schemas.ChatbotAskRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    recommendation_bundle = await build_recommendation_bundle(profile, profile.mode, include_roadmap=True)
    resume_audit = None
    if profile.resume_text:
        resume_audit = await build_resume_audit_payload(profile)

    bookmarks = (
        db.query(models.Bookmark)
.filter(models.Bookmark.user_id == current_user.id)
        .order_by(models.Bookmark.updated_at.desc())
        .all()
    )

    answer, provider, model, suggestions = await generate_ai_chat_response(
        payload.question,
        profile,
        messages=payload.messages,
        recommendation_bundle=recommendation_bundle,
        resume_audit=resume_audit,
        bookmarks=bookmarks,
    )

    return {
        "question": payload.question,
        "answer": answer,
        "provider": provider,
        "model": model,
        "suggestions": suggestions,
    }


@app.get("/chatbot/ask", response_model=schemas.ChatbotResponse)
async def chatbot_ask_legacy(
    q: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = schemas.ChatbotAskRequest(question=q, messages=[])
    return await chatbot_ask(payload=payload, current_user=current_user, db=db)


@app.get("/interview/questions", response_model=schemas.InterviewResponse)
def interview_questions(
    role: str | None = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    target_role = role or profile.desired_role or f"{profile.domain} {profile.mode}"
    return generate_interview_pack(
        target_role,
        profile.skills or [],
        profile.experience_level,
    )


def _interview_ai_http_error(exc: Exception, action: str) -> HTTPException:
    error_code = str(getattr(exc, "code", "") or "")
    upstream_status = getattr(exc, "status_code", None)
    if error_code == "credit_balance_exhausted":
        return HTTPException(status_code=402, detail="OpenAI has no API credits available for this request.")
    if upstream_status == 429:
        return HTTPException(status_code=429, detail="OpenAI rate limit reached. Wait a moment, then try again.")
    if upstream_status == 401:
        return HTTPException(status_code=503, detail="OpenAI rejected the configured API key. Check the backend .env file.")
    return HTTPException(status_code=502, detail=f"OpenAI could not {action}. Please try again.")


@app.post("/interview/review-answer", response_model=schemas.InterviewAnswerReviewResponse)
async def review_interview_answer(
    payload: schemas.InterviewAnswerReviewRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="AI answer review needs OPENAI_API_KEY in the backend .env file.")

    try:
        from openai import OpenAI

        system_prompt = (
            "You are a rigorous but constructive interview answer coach. Evaluate only the answer text provided; "
            "do not assume the candidate has experience or outcomes they did not state. If the answer is gibberish, "
            "unrelated, or too incomplete to assess, set is_evaluable=false, overall_score=0, use empty scores and strengths, "
            "and explain briefly in evaluation_note what is needed. Return valid JSON with keys is_evaluable (boolean), "
            "evaluation_note (string), "
            "overall_score (integer 0-100), scores (integer values for relevance, structure, evidence, clarity), "
            "strengths (2 concise strings), improvements (2-3 concise strings), sample_answer (a short improved answer "
            "using only facts from the candidate's answer; use bracketed placeholders for missing facts)."
        )
        user_prompt = json.dumps({
            "target_role": payload.target_role,
            "candidate_experience_level": profile.experience_level,
            "question_type": payload.question_type,
            "question": payload.question,
            "answer": payload.answer,
            "profile_skills": profile.skills or [],
        }, ensure_ascii=True)

        def _run_review_request() -> str:
            client = OpenAI(api_key=api_key, timeout=35.0)
            response = client.chat.completions.create(
                model=_get_openai_chat_model(),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
            return (response.choices[0].message.content or "").strip()

        raw_review = await asyncio.to_thread(_run_review_request)
        review = json.loads(raw_review)
        scores = review.get("scores") or {}
        return {
            "is_evaluable": bool(review.get("is_evaluable", True)),
            "evaluation_note": str(review.get("evaluation_note", "")),
            "overall_score": max(0, min(100, int(review.get("overall_score", 0)))),
            "scores": {key: max(0, min(100, int(scores.get(key, 0)))) for key in ("relevance", "structure", "evidence", "clarity")},
            "strengths": [str(item) for item in review.get("strengths", [])[:3]],
            "improvements": [str(item) for item in review.get("improvements", [])[:3]],
            "sample_answer": str(review.get("sample_answer", "")),
            "provider": "openai",
            "model": _get_openai_chat_model(),
        }
    except Exception as exc:
        logger.warning("AI interview review failed: %s", exc)
        raise _interview_ai_http_error(exc, "review this answer") from exc

@app.post("/interview/follow-up", response_model=schemas.InterviewFollowUpResponse)
async def interview_follow_up(
    payload: schemas.InterviewFollowUpRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="AI mock interviews need OPENAI_API_KEY in the backend .env file.")

    system_prompt = (
        "You are conducting a realistic, supportive interview. Ask exactly one concise follow-up question "
        "that adapts to the candidate's last answer and tests role-relevant depth. For technical interviews, "
        "probe their reasoning, implementation, trade-offs, or evidence. For HR interviews, ask for a specific "
        "example, their own contribution, or reflection. Use the provided role and skills. Do not give away an "
        "ideal answer, assume unstated experience, or ask a generic question. Return JSON with keys question "
        "and interviewer_note (a brief neutral acknowledgement, no evaluation)."
    )
    user_prompt = json.dumps({
        "role": payload.target_role,
        "candidate_experience_level": profile.experience_level,
        "candidate_skills": profile.skills or [],
        "interview_type": payload.question_type,
        "turn": payload.turn,
        "previous_question": payload.question,
        "candidate_answer": payload.answer,
    }, ensure_ascii=True)

    def _run_follow_up_request() -> str:
        from openai import OpenAI

        response = OpenAI(api_key=api_key, timeout=25.0).chat.completions.create(
            model=_get_openai_chat_model(),
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            response_format={"type": "json_object"},
        )
        return (response.choices[0].message.content or "{}").strip()

    try:
        result = json.loads(await asyncio.to_thread(_run_follow_up_request))
        question = str(result.get("question", "")).strip()
        if not question:
            raise ValueError("AI returned an empty follow-up question")
        return {
            "question": question[:1000],
            "interviewer_note": str(result.get("interviewer_note", "Thank you. Let's explore that a little further."))[:300],
            "provider": "openai",
        }
    except Exception as exc:
        logger.warning("AI interview follow-up failed: %s", exc)
        raise _interview_ai_http_error(exc, "generate a follow-up question") from exc


@app.get("/interview/recordings", response_model=schemas.InterviewRecordingListResponse)
def list_interview_recordings(
    target_role: str | None = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(models.InterviewRecording).filter(models.InterviewRecording.user_id == current_user.id)
    if (target_role or "").strip():
        query = query.filter(models.InterviewRecording.target_role == target_role.strip())

    recordings = (
        query.order_by(models.InterviewRecording.question_type.asc(), models.InterviewRecording.question_index.asc()).all()
    )
    return {"recordings": [_serialize_interview_recording(recording) for recording in recordings]}


@app.post("/interview/recordings", response_model=schemas.InterviewRecordingOut)
async def upload_interview_recording(
    audio: UploadFile = File(...),
    target_role: str = Form(...),
    question_key: str = Form(...),
    question_type: str = Form(...),
    question_index: int = Form(...),
    question_text: str = Form(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    normalized_role = target_role.strip()
    normalized_key = question_key.strip()
    normalized_type = question_type.strip().lower()
    normalized_question = question_text.strip()

    if not normalized_role:
        raise HTTPException(status_code=400, detail="Target role is required.")
    if not normalized_key:
        raise HTTPException(status_code=400, detail="Question key is required.")
    if normalized_type not in {"technical", "hr"}:
        raise HTTPException(status_code=400, detail="Question type must be technical or hr.")
    if not normalized_question:
        raise HTTPException(status_code=400, detail="Question text is required.")

    content = await audio.read()
    content_type = (audio.content_type or "audio/webm").split(";")[0].strip().lower()
    extension = Path(audio.filename or "recording.webm").suffix.lower() or ".webm"

    if content_type not in {"audio/webm", "audio/wav", "audio/mp4", "audio/mpeg", "audio/ogg"}:
        raise HTTPException(status_code=400, detail="Unsupported audio format. Use webm, wav, mp4, mp3, or ogg.")
    if extension not in {".webm", ".wav", ".mp4", ".mp3", ".ogg", ".m4a"}:
        raise HTTPException(status_code=400, detail="Unsupported audio file extension.")
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded audio is empty.")
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Audio file is too large. Keep recordings under 10 MB.")

    existing = (
        db.query(models.InterviewRecording)
        .filter(
            models.InterviewRecording.user_id == current_user.id,
            models.InterviewRecording.target_role == normalized_role,
            models.InterviewRecording.question_key == normalized_key,
        )
        .first()
    )

    old_file_path = None
    if existing:
        old_file_path = INTERVIEW_RECORDINGS_DIR / existing.stored_filename

    stored_filename = f"user-{current_user.id}-{uuid4().hex}{extension}"
    (INTERVIEW_RECORDINGS_DIR / stored_filename).write_bytes(content)

    recording = existing or models.InterviewRecording(user_id=current_user.id)
    recording.target_role = normalized_role
    recording.question_key = normalized_key
    recording.question_type = normalized_type
    recording.question_index = question_index
    recording.question_text = normalized_question
    recording.original_filename = audio.filename or f"{normalized_key}{extension}"
    recording.stored_filename = stored_filename
    recording.content_type = content_type
    recording.file_size = len(content)

    if not existing:
        db.add(recording)

    # Gamification
    profile = db.query(models.Profile).filter(models.Profile.user_id == current_user.id).first()
    if profile:
        profile.weekly_mock_interviews += 1
        if "first_mock_interview" not in profile.badges:
            profile.badges = list(profile.badges) + ["first_mock_interview"]
        
    db.commit()
    db.refresh(recording)

    if old_file_path and old_file_path.name != stored_filename and old_file_path.exists():
        old_file_path.unlink(missing_ok=True)

    return _serialize_interview_recording(recording)


@app.delete("/interview/recordings/{recording_id}", response_model=schemas.InterviewRecordingDeleteResponse)
def delete_interview_recording(
    recording_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recording = (
        db.query(models.InterviewRecording)
        .filter(
            models.InterviewRecording.id == recording_id,
            models.InterviewRecording.user_id == current_user.id,
        )
        .first()
    )
    if not recording:
        raise HTTPException(status_code=404, detail="Interview recording not found.")

    file_path = INTERVIEW_RECORDINGS_DIR / recording.stored_filename
    db.delete(recording)
    db.commit()
    if file_path.exists():
        file_path.unlink(missing_ok=True)

    return {"detail": "Interview recording deleted."}


@app.post("/interview/recordings/{recording_id}/review-audio", response_model=schemas.InterviewAudioReviewResponse)
async def review_interview_recording_audio(
    recording_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recording = (
        db.query(models.InterviewRecording)
        .filter(
            models.InterviewRecording.id == recording_id,
            models.InterviewRecording.user_id == current_user.id,
        )
        .first()
    )
    if not recording:
        raise HTTPException(status_code=404, detail="Interview recording not found.")

    audio_path = INTERVIEW_RECORDINGS_DIR / recording.stored_filename
    if not audio_path.is_file():
        raise HTTPException(status_code=404, detail="The saved audio file could not be found.")
    try:
        def _transcribe_recording() -> str:
            model = _get_local_whisper_model()
            segments, _info = model.transcribe(str(audio_path), vad_filter=True)
            return " ".join(segment.text.strip() for segment in segments if segment.text.strip()).strip()

        transcript = await asyncio.to_thread(_transcribe_recording)
        if len(transcript) < 8:
            raise HTTPException(status_code=422, detail="The recording did not contain enough clear speech to review. Try recording your answer again.")

        profile = get_profile_or_404(db, current_user.id)
        system_prompt = (
            "You are an interview coach. Evaluate this candidate's spoken answer using only the transcript and supplied profile. "
            "Score answer quality (relevance to question, evidence, reasoning) and communication (clear structure, concise wording, "
            "fluency markers such as repeated filler words, and understandable phrasing). Do not infer vocal tone, confidence, "
            "pronunciation, volume, or emotion because you only receive a transcript. Do not invent candidate facts. Give actionable, "
            "specific feedback. Return valid JSON with integer scores 0-100: answer_score, communication_score, clarity, structure, "
            "concision, fluency. Also return strengths (up to 3 short strings) and improvements (up to 3 short strings)."
        )
        user_prompt = json.dumps({
            "target_role": recording.target_role,
            "candidate_experience_level": profile.experience_level,
            "profile_skills": profile.skills or [],
            "question_type": recording.question_type,
            "question": recording.question_text,
            "spoken_answer_transcript": transcript,
        }, ensure_ascii=True)

        ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(180.0, connect=5.0)) as client:
                response = await client.post(
                    f"{ollama_url}/api/chat",
                    json={
                        "model": ollama_model,
                        "stream": False,
                        "format": "json",
                        "options": {"temperature": 0.2},
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                response.raise_for_status()
                review_text = response.json().get("message", {}).get("content", "{}")
        except httpx.ConnectError as exc:
            raise HTTPException(
                status_code=503,
                detail="Could not connect to Ollama. Start the Ollama app and make sure the configured model is installed.",
            ) from exc
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                raise HTTPException(
                    status_code=503,
                    detail=f"Ollama model '{ollama_model}' was not found. In a terminal, run: ollama run {ollama_model}",
                ) from exc
            raise HTTPException(status_code=502, detail="Ollama could not review this recording. Please try again.") from exc

        review = json.loads(clean_json_response(review_text))
        answer_score = max(0, min(100, int(review.get("answer_score", 0))))
        communication_score = max(0, min(100, int(review.get("communication_score", 0))))
        score_values = {
            key: max(0, min(100, int((review.get("scores") or {}).get(key, 0))))
            for key in ("clarity", "structure", "concision", "fluency")
        }
        return {
            "transcript": transcript,
            "overall_score": round((answer_score + communication_score) / 2),
            "answer_score": answer_score,
            "communication_score": communication_score,
            "scores": score_values,
            "strengths": [str(item) for item in review.get("strengths", [])[:3]],
            "improvements": [str(item) for item in review.get("improvements", [])[:3]],
            "provider": "ollama + faster-whisper",
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Interview audio review failed: %s", exc)
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(status_code=502, detail="Could not transcribe and review this recording. Please try again.") from exc


def clean_json_response(text: str) -> str:
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


def generate_mock_tailoring_response(resume_text: str, user_skills: list[str], payload: schemas.ResumeTailorRequest, user_name: str) -> dict:
    job_desc = (payload.job_description or "").lower()
    possible_skills = ["python", "javascript", "react", "node.js", "fastapi", "docker", "kubernetes", "sql", "aws", "git"]
    matched = [s for s in user_skills if s.lower() in job_desc]
    missing = [s for s in possible_skills if s in job_desc and s.lower() not in [m.lower() for m in matched]]
    if not missing:
        missing = ["docker", "system design"]

    return {
        "original_skills_found": matched,
        "missing_skills_found": missing,
        "ats_score_before": 65 if len(matched) > 2 else 40,
        "ats_score_after": 92,
        "tailored_summary": f"Identified key requirements for the {payload.job_title} role (like {', '.join(missing[:2])}) and optimized resume bullets to demonstrate hands-on experience.",
        "tailored_bullets": [
            {
                "original": f"Developed backend applications using {', '.join(matched[:2]) if matched else 'Python'}.",
                "suggested": f"Engineered scalable backend service APIs leveraging {', '.join(matched[:2]) if matched else 'Python'}, incorporating {missing[0]} workflows to improve application portability and containerized testing.",
                "justification": f"Explicitly showcases {missing[0]} which is a primary requirement in the job description."
            },
            {
                "original": "Worked in an agile team to ship updates.",
                "suggested": "Collaborated in a cross-functional agile squad to deploy production updates, utilizing Git and CI/CD pipelines to slash build release overhead.",
                "justification": "Highlights modern engineering practices (CI/CD) and collaboration skills relevant to the role."
            }
        ],
        "cover_letter": (
            f"Dear Hiring Team,\n\n"
            f"I am writing to express my strong interest in the {payload.job_title} position at {payload.company_name or 'your company'}. "
            f"With a solid background in {', '.join(user_skills[:3]) if user_skills else 'software engineering'} and a proven track record "
            f"of building robust systems, I am excited about the opportunity to contribute to your team.\n\n"
            f"My resume highlights my experience in designing scalable services, and I have recently honed my skills "
            f"in {', '.join(missing[:2])} to directly align with the requirements of this role. I am confident that "
            f"my background makes me an excellent fit.\n\n"
            f"Thank you for your time and consideration. I look forward to discussing how my skills and experience "
            f"can benefit {payload.company_name or 'your company'}.\n\n"
            f"Sincerely,\n"
            f"{user_name}"
        )
    }


async def tailor_resume_with_ai(
    resume_text: str,
    user_skills: list[str],
    payload: schemas.ResumeTailorRequest,
    user_name: str,
) -> dict:
    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key:
        logger.warning("OPENAI_API_KEY not configured. Using fallback mock resume tailoring response.")
        return generate_mock_tailoring_response(resume_text, user_skills, payload, user_name)

    try:
        from openai import OpenAI
    except ImportError:
        logger.warning("OpenAI SDK is not installed. Using fallback mock resume tailoring response.")
        return generate_mock_tailoring_response(resume_text, user_skills, payload, user_name)

    model = _get_openai_chat_model()
    system_prompt = (
        "You are an expert technical recruiter and resume writer. "
        "Analyze the user's resume text, current skills, and the job description details. "
        "Output a JSON object ONLY. Do not wrap in markdown or include any explanations outside the JSON. "
        "Do not include markdown code block characters like ```json. Just raw text starting with '{' and ending with '}'. "
        f"Sign off the cover letter specifically with the candidate's name: {user_name}. "
        "The JSON schema must exactly be:\n"
        "{\n"
        '  "original_skills_found": ["skill1", "skill2"],\n'
        '  "missing_skills_found": ["skill3", "skill4"],\n'
        '  "ats_score_before": 45,\n'
        '  "ats_score_after": 92,\n'
        '  "tailored_summary": "Short explanation of strategies used to tailor the resume",\n'
        '  "tailored_bullets": [\n'
        "    {\n"
        '      "original": "Original bullet point text from resume",\n'
        '      "suggested": "Improved, tailored bullet point incorporating missing skills/keywords",\n'
        '      "justification": "Why this improvement helps pass ATS and fits the job"\n'
        "    }\n"
        "  ],\n"
        '  "cover_letter": "The complete cover letter text, custom-written for this role and company."\n'
        "}"
    )

    user_content = (
        f"USER NAME: {user_name}\n\n"
        f"USER RESUME TEXT:\n{resume_text}\n\n"
        f"USER CURRENT SKILLS: {', '.join(user_skills)}\n\n"
        f"TARGET JOB TITLE: {payload.job_title}\n"
        f"TARGET COMPANY NAME: {payload.company_name or 'N/A'}\n"
        f"TARGET JOB DESCRIPTION:\n{payload.job_description}\n"
    )

    input_messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content}
    ]

    def _run_openai_request() -> str:
        client = OpenAI(api_key=api_key, timeout=45.0)
        response = client.chat.completions.create(
            model=model,
            messages=input_messages,
        )
        return (response.choices[0].message.content or "").strip()

    try:
        raw_response = await asyncio.to_thread(_run_openai_request)
        cleaned = clean_json_response(raw_response)
        parsed = json.loads(cleaned)
        
        required_keys = {"original_skills_found", "missing_skills_found", "ats_score_before", "ats_score_after", "tailored_summary", "tailored_bullets", "cover_letter"}
        if all(k in parsed for k in required_keys):
            return parsed
        else:
            logger.error("Parsed JSON missing keys: %s", parsed)
            raise ValueError("Invalid JSON schema from AI")
    except Exception as exc:
        logger.exception("AI resume tailoring failed, using fallback mock: %s", exc)
        return generate_mock_tailoring_response(resume_text, user_skills, payload, user_name)


@app.post("/resume/tailor", response_model=schemas.ResumeTailorResponse)
async def tailor_resume(
    payload: schemas.ResumeTailorRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(db, current_user.id)
    if not profile.resume_text or not profile.resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No resume text found. Please upload your resume first on the Resume Upload page."
        )

    result = await tailor_resume_with_ai(
        profile.resume_text,
        profile.skills or [],
        payload,
        current_user.full_name
    )
    return result

@app.post("/resume/export-pdf")
def export_resume_pdf(
    payload: schemas.PDFExportRequest,
    current_user: models.User = Depends(get_current_user)
):
    try:
        pdf_bytes = generate_pdf_from_html(payload.html)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=Resume_Preview.pdf"}
        )
    except Exception as e:
        logger.exception(f"Failed to generate PDF: {e}")
        import traceback
        with open("pdf_error.log", "w") as f:
            f.write(traceback.format_exc())
        raise HTTPException(status_code=500, detail="Failed to generate PDF")


@app.post("/resume/export-docx")
def export_resume_docx(
    payload: schemas.DOCXExportRequest,
    current_user: models.User = Depends(get_current_user)
):
    try:
        from docx_generator import generate_docx_from_data
        
        docx_bytes = generate_docx_from_data(payload.model_dump())
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": "attachment; filename=Resume_Generated.docx"}
        )
    except Exception as e:
        logger.exception(f"Failed to generate DOCX: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate DOCX")

@app.post("/resume/star-audit", response_model=schemas.StarAuditResponse)
async def star_audit(
    payload: schemas.StarAuditRequest,
    current_user: models.User = Depends(get_current_user)
):
    try:
        from openai import AsyncOpenAI
        import json
        client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY", ""))
        
        prompt = f"""
        You are an expert technical recruiter and resume writer. 
        Analyze the following list of resume bullet points.
        Identify weak, generic statements that lack quantifiable metrics (numbers, percentages, timeframes).
        For each bullet, return a JSON object with:
        - "original": the exact original string
        - "is_weak": boolean (true if it lacks metrics or impact, false if it is already strong)
        - "critique": a short 1-sentence critique of why it is weak (if applicable)
        - "suggested_rewrite": a highly professional, quantified rewrite using the STAR method (Situation, Task, Action, Result). Make up plausible metrics if none exist, but keep them realistic for a software engineer / professional. If the bullet is already strong, suggest a minor optimization or just repeat it.
        
        Bullets to analyze:
        {json.dumps(payload.bullets)}
        
        Return ONLY a JSON object in this exact format:
        {{
            "audits": [
                {{
                    "original": "...",
                    "is_weak": true,
                    "critique": "...",
                    "suggested_rewrite": "..."
                }}
            ]
        }}
        """
        
        response = await client.chat.completions.create(
            model=_get_openai_chat_model(),
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            response_format={{ "type": "json_object" }}
        )
        
        raw_content = response.choices[0].message.content
        cleaned = clean_json_response(raw_content)
        parsed = json.loads(cleaned)
        
        return parsed
    except Exception as e:
        logger.exception(f"Failed to perform STAR audit: {e}")
        raise HTTPException(status_code=500, detail="Failed to perform STAR audit")

from pydantic import BaseModel
class OpenAIKeyUpdate(BaseModel):
    api_key: str
    admin_password: str

# ---------------------------------------------------------------------
# Admin: learning catalogue and job board health
# ---------------------------------------------------------------------
class AdminRequest(BaseModel):
    admin_password: str


class BoardPayload(BaseModel):
    admin_password: str
    company: str | None = None
    platform: str | None = None
    token: str | None = None
    country: str | None = None
    enabled: bool | None = None


class LearningPayload(BaseModel):
    admin_password: str
    family: str | None = None
    kind: str | None = None
    name: str | None = None
    provider: str | None = None
    url: str | None = None
    sort_order: int | None = None
    enabled: bool | None = None


def _require_admin(password: str | None) -> None:
    expected = os.getenv("ADMIN_PASSWORD", "admin123")
    if (password or "") != expected:
        raise HTTPException(status_code=401, detail="Invalid admin password")


@app.post("/admin/learning/list")
def admin_learning_list(payload: AdminRequest, db: Session = Depends(get_db)):
    """Every course and certificate, for the admin screen."""
    _require_admin(payload.admin_password)
    return {"items": catalog_store.list_learning(db)}


@app.post("/admin/learning")
def admin_learning_create(payload: LearningPayload, db: Session = Depends(get_db)):
    _require_admin(payload.admin_password)
    if not (payload.family and payload.kind in ("course", "certificate") and payload.name and payload.url):
        raise HTTPException(status_code=400, detail="family, kind, name and url are required")
    item = catalog_store.create_learning(
        db,
        family=payload.family,
        kind=payload.kind,
        name=payload.name,
        provider=payload.provider,
        url=payload.url,
        sort_order=payload.sort_order,
        enabled=True if payload.enabled is None else payload.enabled,
    )
    return item


@app.patch("/admin/learning/{item_id}")
def admin_learning_update(item_id: int, payload: LearningPayload, db: Session = Depends(get_db)):
    _require_admin(payload.admin_password)
    item = catalog_store.update_learning(
        db,
        item_id,
        family=payload.family,
        kind=payload.kind,
        name=payload.name,
        provider=payload.provider,
        url=payload.url,
        sort_order=payload.sort_order,
        enabled=payload.enabled,
    )
    if not item:
        raise HTTPException(status_code=404, detail="That item no longer exists.")
    return item


@app.delete("/admin/learning/{item_id}")
def admin_learning_delete(item_id: int, admin_password: str = Query(""), db: Session = Depends(get_db)):
    _require_admin(admin_password)
    if not catalog_store.delete_learning(db, item_id):
        raise HTTPException(status_code=404, detail="That item no longer exists.")
    return {"deleted": True}


# The two throwaway accounts an agent created while verifying the live site.
# This endpoint exists only to remove them: it will not delete any other
# address, it refuses an account that holds real work, and it is safe to leave
# in place because it can never match anything else.
TEST_ACCOUNT_EMAILS = (
    "jenanishine07+nextstepverify@gmail.com",
    "nextstep.audit.verify@gmail.com",
)


@app.post("/admin/users/delete-test-accounts")
def delete_test_accounts(admin_password: str = Query(""), db: Session = Depends(get_db)):
    _require_admin(admin_password)
    before = {
        "users": db.query(models.User).count(),
        "profiles": db.query(models.Profile).count(),
    }
    deleted: list[str] = []
    skipped: dict[str, str] = {}
    for email in TEST_ACCOUNT_EMAILS:
        user = db.query(models.User).filter(models.User.email == email).first()
        if not user:
            skipped[email] = "no such account"
            continue
        # Only real work counts as data worth protecting: a saved job or a
        # tracked application. Recommendation views are telemetry the page
        # writes on its own and go with the account.
        held = {
            "bookmarks": db.query(models.Bookmark).filter(models.Bookmark.user_id == user.id).count(),
            "tracked_jobs": db.query(models.TrackedJob).filter(models.TrackedJob.user_id == user.id).count(),
        }
        if any(held.values()):
            skipped[email] = f"holds data, left alone: {held}"
            continue
        db.delete(user)
        deleted.append(email)
    db.commit()
    after = {
        "users": db.query(models.User).count(),
        "profiles": db.query(models.Profile).count(),
    }
    return {"deleted": deleted, "skipped": skipped, "before": before, "after": after}


@app.post("/admin/learning/health-check")
async def admin_learning_health_check(payload: AdminRequest, db: Session = Depends(get_db)):
    """Re-check every course and certificate link and record the result.

    A 404 or 410 is recorded as dead and the item stops being shown; a 403 is
    recorded as blocked and left visible, because the site is answering a bot
    wall, not saying the page is gone.
    """
    _require_admin(payload.admin_password)
    items = catalog_store.list_learning(db)
    codes: dict[int, int | None] = {}

    async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (compatible; NextStepLinkCheck/1.0)"}) as client:
        semaphore = asyncio.Semaphore(8)

        async def check(item):
            async with semaphore:
                try:
                    response = await client.get(item["url"])
                    codes[item["id"]] = response.status_code
                except Exception:
                    codes[item["id"]] = None

        await asyncio.gather(*(check(item) for item in items))

    summary = {"ok": 0, "dead": 0, "blocked": 0, "error": 0}
    for item in items:
        result = catalog_store.classify_status(codes.get(item["id"]))
        summary[result] += 1
        catalog_store.record_link_status(db, item["id"], result)
    return {"checked": len(items), **summary}


class CourseImport(BaseModel):
    admin_password: str
    items: list[dict] = []


@app.post("/admin/courses/import")
def admin_courses_import(payload: CourseImport, db: Session = Depends(get_db)):
    """Merge feed rows into the catalogue, de-duplicated by url."""
    _require_admin(payload.admin_password)
    rows = [row for row in payload.items if row.get("url") and row.get("name") and row.get("family")]
    return catalog_store.import_courses(db, rows)


@app.post("/admin/courses/sync")
async def admin_courses_sync(payload: AdminRequest, db: Session = Depends(get_db)):
    """Pull the two small feeds straight from the backend.

    Microsoft's catalogue is a 14 MB download, too big for a 512 MB instance to
    parse safely, so it is fetched by the scheduled GitHub job instead.
    """
    _require_admin(payload.admin_password)
    rows: list[dict] = []
    notes: dict[str, int] = {}
    async with httpx.AsyncClient(timeout=45.0, follow_redirects=True, headers={"User-Agent": "NextStepCourseSync/1.0"}) as client:
        try:
            response = await client.get(course_sources.FRU_COURSES_URL)
            fru = course_sources.normalize_fru(response.json())
            rows.extend(fru)
            notes["fru"] = len(fru)
        except Exception:
            notes["fru"] = 0
        try:
            response = await client.get(course_sources.FREECODEcamp_URL)
            fcc = course_sources.normalize_freecodecamp(response.json())
            rows.extend(fcc)
            notes["freecodecamp"] = len(fcc)
        except Exception:
            notes["freecodecamp"] = 0
    result = catalog_store.import_courses(db, rows)
    return {**result, "sources": notes}


@app.post("/admin/boards/list")
def admin_boards_list(payload: AdminRequest, db: Session = Depends(get_db)):
    _require_admin(payload.admin_password)
    return {"boards": catalog_store.list_boards(db)}


@app.post("/admin/boards/{board_id}/toggle")
def admin_board_toggle(board_id: int, payload: BoardPayload, db: Session = Depends(get_db)):
    _require_admin(payload.admin_password)
    board = catalog_store.set_board_enabled(db, board_id, bool(payload.enabled))
    if not board:
        raise HTTPException(status_code=404, detail="That board no longer exists.")
    return board


@app.post("/admin/boards/{board_id}/remove")
def admin_board_remove(board_id: int, payload: AdminRequest, db: Session = Depends(get_db)):
    _require_admin(payload.admin_password)
    if not catalog_store.remove_board(db, board_id):
        raise HTTPException(status_code=404, detail="That board no longer exists.")
    return {"removed": True}


@app.post("/admin/boards")
def admin_board_add(payload: BoardPayload, db: Session = Depends(get_db)):
    _require_admin(payload.admin_password)
    if not (payload.company and payload.platform and payload.token):
        raise HTTPException(status_code=400, detail="company, platform and token are required")
    return catalog_store.add_board(db, payload.company, payload.platform, payload.token, payload.country)


@app.post("/admin/config/openai")
def update_openai_key(payload: OpenAIKeyUpdate):
    expected_password = os.getenv("ADMIN_PASSWORD", "admin123")
    if payload.admin_password != expected_password:
        raise HTTPException(status_code=401, detail="Invalid admin password")
    
    try:
        from dotenv import set_key
        # Update in-memory environment variable immediately
        os.environ["OPENAI_API_KEY"] = payload.api_key
        
        # Determine .env path
        env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
        
        # Persist to .env file
        set_key(env_path, "OPENAI_API_KEY", payload.api_key)
        
        return {"status": "success", "message": "API key updated successfully"}
    except Exception as e:
        logger.exception(f"Failed to update API key: {e}")
        raise HTTPException(status_code=500, detail="Failed to update API key")
