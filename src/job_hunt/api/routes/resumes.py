"""Resume management endpoints."""

from __future__ import annotations

import logging
import re
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.schemas import (
    JdSkill,
    ResumeKeywordCount,
    ResumeMatchRequest,
    ResumeMatchResponse,
    ResumeParsingResponse,
    ResumePatchRequest,
    ResumeResponse,
)
from job_hunt.ingestion.normalize import extract_skills
from job_hunt.intelligence.match_engine import match_resume_to_job
from job_hunt.models import Job, Resume
from job_hunt.settings import get_data_dir

router = APIRouter()
log = logging.getLogger(__name__)

MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MB

ROLE_SIGNALS: list[tuple[str, list[str]]] = [
    (
        "GenAI",
        [
            "generative ai",
            "llm",
            "langchain",
            "rag",
            "openai",
            "anthropic",
            "gpt",
            "diffusers",
            "langsmith",
        ],
    ),
    (
        "ML",
        [
            "machine learning",
            "pytorch",
            "tensorflow",
            "jax",
            "mlops",
            "mlflow",
            "model training",
            "deep learning",
            "neural",
        ],
    ),
    (
        "Data",
        [
            "data pipeline",
            "spark",
            "airflow",
            "dbt",
            "data engineer",
            "data warehouse",
            "bigquery",
            "snowflake",
        ],
    ),
    (
        "Fullstack",
        ["react", "vue", "svelte", "next.js", "frontend", "full stack", "fullstack", "full-stack"],
    ),
]

_STOPWORDS: set[str] = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "are",
    "was",
    "you",
    "your",
    "our",
    "will",
    "have",
    "has",
    "been",
    "from",
    "they",
    "their",
    "what",
    "about",
    "not",
    "but",
    "can",
    "all",
    "more",
    "also",
    "its",
    "how",
    "who",
    "any",
    "some",
    "into",
    "than",
    "when",
    "would",
    "should",
    "could",
    "may",
    "other",
    "over",
    "such",
    "well",
    "just",
}


def _resumes_dir() -> Path:
    d = get_data_dir() / "resumes"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _derive_role_profile(text: str) -> str:
    lower = text.lower()
    for profile, signals in ROLE_SIGNALS:
        if any(s in lower for s in signals):
            return profile
    return "Backend"


def _extract_text(data: bytes) -> str:
    try:
        import io

        import pdfplumber

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception:
        log.warning("Could not read text from the PDF", exc_info=True)
        return ""


def _extract_keywords(text: str) -> dict[str, int]:
    tokens = re.findall(r"[a-z]\w+", text.lower())
    counts: Counter = Counter()
    for t in tokens:
        if t not in _STOPWORDS and len(t) > 2:
            counts[t] += 1
    return dict(counts.most_common(100))


def _to_response(r: Resume) -> ResumeResponse:
    return ResumeResponse(
        id=r.id,
        name=r.name,
        tags=r.tags or [],
        roleProfile=r.role_profile,
        extractedSkills=r.extracted_skills or [],
        extractedText=r.extracted_text,
        uploadedAt=r.uploaded_at.isoformat() + "Z",
        version=r.version,
        filenameOriginal=r.filename_original,
        isActive=r.is_active,
        applicationsCount=r.applications_count,
        interviewsCount=r.interviews_count,
        offersCount=r.offers_count,
    )


@router.post("/api/resumes", response_model=ResumeResponse)
async def upload_resume(
    file: UploadFile,
    name: str = Form(default=""),
    version: str = Form(default="v1"),
    role_profile: str = Form(default=""),
    tags: str = Form(default=""),
    db: Session = Depends(get_db),
) -> ResumeResponse:
    data = await file.read()
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(status_code=422, detail="File exceeds 10 MB limit")
    if b"%PDF-" not in data[:1024]:
        raise HTTPException(status_code=422, detail="Only PDF files are accepted")

    resume_id = str(uuid.uuid4())
    stored_name = f"{resume_id}.pdf"
    dest = _resumes_dir() / stored_name
    dest.write_bytes(data)

    text = _extract_text(data)
    skills = extract_skills(text)
    derived_profile = role_profile.strip() or _derive_role_profile(text)
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    display_name = name.strip() or (file.filename or "Resume").removesuffix(".pdf")

    resume = Resume(
        id=resume_id,
        filename_original=file.filename or stored_name,
        filename_stored=stored_name,
        name=display_name,
        tags=tag_list,
        role_profile=derived_profile,
        extracted_skills=skills,
        extracted_text=text or None,
        uploaded_at=datetime.utcnow(),
        version=version,
    )
    db.add(resume)
    db.flush()
    return _to_response(resume)


@router.get("/api/resumes", response_model=list[ResumeResponse])
def list_resumes(db: Session = Depends(get_db)) -> list[ResumeResponse]:
    rows = (
        db.execute(
            select(Resume).where(Resume.is_active == True).order_by(Resume.uploaded_at.desc())  # noqa: E712
        )
        .scalars()
        .all()
    )
    return [_to_response(r) for r in rows]


@router.get("/api/resumes/{resume_id}", response_model=ResumeResponse)
def get_resume(resume_id: str, db: Session = Depends(get_db)) -> ResumeResponse:
    r = db.execute(select(Resume).where(Resume.id == resume_id)).scalar_one_or_none()
    if r is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return _to_response(r)


@router.patch("/api/resumes/{resume_id}", response_model=ResumeResponse)
def patch_resume(
    resume_id: str,
    body: ResumePatchRequest,
    db: Session = Depends(get_db),
) -> ResumeResponse:
    r = db.execute(select(Resume).where(Resume.id == resume_id)).scalar_one_or_none()
    if r is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    if body.name is not None:
        r.name = body.name
    if body.tags is not None:
        r.tags = body.tags
    if body.version is not None:
        r.version = body.version
    if body.roleProfile is not None:
        r.role_profile = body.roleProfile
    db.flush()
    return _to_response(r)


@router.delete("/api/resumes/{resume_id}", status_code=204)
def delete_resume(resume_id: str, db: Session = Depends(get_db)) -> None:
    r = db.execute(select(Resume).where(Resume.id == resume_id)).scalar_one_or_none()
    if r is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    r.is_active = False
    db.flush()


@router.get("/api/resumes/{resume_id}/download")
def download_resume(resume_id: str, db: Session = Depends(get_db)) -> FileResponse:
    r = db.execute(select(Resume).where(Resume.id == resume_id)).scalar_one_or_none()
    if r is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    path = _resumes_dir() / r.filename_stored
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(
        path=str(path),
        media_type="application/pdf",
        filename=r.filename_original,
    )


@router.post("/api/resumes/{resume_id}/parse", response_model=ResumeParsingResponse)
def parse_resume(resume_id: str, db: Session = Depends(get_db)) -> ResumeParsingResponse:
    r = db.execute(select(Resume).where(Resume.id == resume_id)).scalar_one_or_none()
    if r is None:
        raise HTTPException(status_code=404, detail="Resume not found")

    stored_path = _resumes_dir() / r.filename_stored
    if not stored_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    data = stored_path.read_bytes()
    text = _extract_text(data)
    skills = extract_skills(text)
    keywords = _extract_keywords(text)
    profile = _derive_role_profile(text)

    # Update stored data
    r.extracted_text = text or None
    r.extracted_skills = skills
    r.role_profile = profile
    db.flush()

    return ResumeParsingResponse(
        extractedText=text,
        extractedSkills=skills,
        keywords=[ResumeKeywordCount(keyword=k, count=v) for k, v in keywords.items()],
        roleProfile=profile,
    )


@router.post("/api/resumes/match", response_model=ResumeMatchResponse)
def match_resume(
    body: ResumeMatchRequest,
    db: Session = Depends(get_db),
) -> ResumeMatchResponse:
    resume = db.execute(select(Resume).where(Resume.id == body.resumeId)).scalar_one_or_none()
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Ids look like "db:12"; other ids belong to jobs we do not store.
    job_id = body.jobId.removeprefix("db:")
    job = db.get(Job, int(job_id)) if job_id.isdecimal() else None
    jd_text = body.jdText or (job.jd_text if job else None) or ""
    jd_skills = body.jdSkills or [
        JdSkill(name=name) for name in (job.tech_tags if job else None) or []
    ]

    result = match_resume_to_job(
        resume_skills=resume.extracted_skills or [],
        resume_text=resume.extracted_text,
        resume_role_profile=resume.role_profile,
        jd_skills=jd_skills,
        jd_text=jd_text,
        jd_role_profile=body.jdRoleProfile,
        jd_seniority=body.jdSeniority,
        jd_min_years=body.jdMinYears,
        jd_requires_degree=body.jdRequiresDegree,
    )

    return ResumeMatchResponse(
        score=result.score,
        matchedSkills=result.matched_skills,
        missingSkills=result.missing_skills,
        atsScore=result.ats_score,
        skillOverlap=result.skill_overlap,
        experienceAlignment=result.experience_alignment,
        roleAlignment=result.role_alignment,
        seniorityAlignment=result.seniority_alignment,
        keywordDensity=result.keyword_density,
        educationMatch=result.education_match,
        missingPenalty=result.missing_penalty,
        confidenceLabel=result.confidence_label,
    )
