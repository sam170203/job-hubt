"""Skill tracker API endpoints — used by the Next.js skills page."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.schemas import CreateSkillRequest, PatchSkillRequest
from job_hunt.models import SkillTracker

router = APIRouter()


@router.get("/api/skills")
def list_skills(db: Session = Depends(get_db)) -> list[dict]:
    rows = (
        db.execute(
            select(SkillTracker).order_by(SkillTracker.stars.asc(), SkillTracker.skill_name.asc())
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": s.id,
            "skillName": s.skill_name,
            "stars": s.stars,
            "createdAt": s.created_at.isoformat() + "Z",
            "updatedAt": s.updated_at.isoformat() + "Z",
        }
        for s in rows
    ]


@router.post("/api/skills")
def create_skill(body: CreateSkillRequest, db: Session = Depends(get_db)) -> dict:
    skill_name = body.skillName

    existing = db.execute(
        select(SkillTracker).where(SkillTracker.skill_name == skill_name)
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail=f"Skill '{skill_name}' already exists")

    now = datetime.utcnow()
    skill = SkillTracker(skill_name=skill_name, stars=0, created_at=now, updated_at=now)
    db.add(skill)
    db.flush()
    return {
        "id": skill.id,
        "skillName": skill.skill_name,
        "stars": skill.stars,
        "createdAt": skill.created_at.isoformat() + "Z",
        "updatedAt": skill.updated_at.isoformat() + "Z",
    }


@router.patch("/api/skills/{skill_id}")
def update_skill(skill_id: int, body: PatchSkillRequest, db: Session = Depends(get_db)) -> dict:
    skill = db.get(SkillTracker, skill_id)
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found")

    if body.stars is not None:
        skill.stars = max(0, min(body.stars, 5))
    if body.skillName is not None:
        skill.skill_name = body.skillName
    skill.updated_at = datetime.utcnow()
    db.flush()
    return {
        "id": skill.id,
        "skillName": skill.skill_name,
        "stars": skill.stars,
        "createdAt": skill.created_at.isoformat() + "Z",
        "updatedAt": skill.updated_at.isoformat() + "Z",
    }


@router.delete("/api/skills/{skill_id}", status_code=204)
def delete_skill(skill_id: int, db: Session = Depends(get_db)) -> None:
    skill = db.get(SkillTracker, skill_id)
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found")
    db.delete(skill)
