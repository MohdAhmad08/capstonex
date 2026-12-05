from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.profile import Skill, StudentProfile, StudentSkill
from app.models.user import User
from app.schemas.profile import ProfileOut, ProfileUpdate, StudentSkillOut
from app.services.audit import record_audit_log

router = APIRouter(prefix="/profiles", tags=["Student Profiles"])


def _calculate_completion(p: StudentProfile) -> float:
    checks = [
        bool(p.university),
        bool(p.course),
        bool(p.branch),
        bool(p.year),
        bool(p.programming_languages),
        bool(p.frameworks),
        bool(p.databases),
        bool(p.ai_ml_skills or p.cloud_skills or p.cybersecurity_skills),
        bool(p.interests),
        bool(p.preferred_domain),
        bool(p.available_resources),
        bool(p.research_goals),
        bool(p.career_goals),
    ]
    return round((sum(1 for c in checks if c) / len(checks)) * 100.0, 1)


def _serialize_profile(p: StudentProfile) -> ProfileOut:
    skills_out = [
        StudentSkillOut(
            id=ss.id,
            skill_name=ss.skill.name,
            category=ss.skill.category,
            proficiency_level=ss.proficiency_level,
            years_experience=ss.years_experience,
        )
        for ss in p.student_skills
        if ss.skill
    ]
    return ProfileOut(
        id=p.id,
        user_id=p.user_id,
        university=p.university,
        course=p.course,
        branch=p.branch,
        year=p.year,
        bio=p.bio,
        programming_languages=p.programming_languages,
        frameworks=p.frameworks,
        databases=p.databases,
        ai_ml_skills=p.ai_ml_skills,
        cloud_skills=p.cloud_skills,
        cybersecurity_skills=p.cybersecurity_skills,
        interests=p.interests,
        preferred_domain=p.preferred_domain,
        project_duration_weeks=p.project_duration_weeks,
        team_size=p.team_size,
        budget_tier=p.budget_tier,
        available_resources=p.available_resources,
        difficulty_preference=p.difficulty_preference,
        research_goals=p.research_goals,
        career_goals=p.career_goals,
        completion_percentage=p.completion_percentage,
        skills=skills_out,
        updated_at=p.updated_at,
    )


@router.get("/me", response_model=ProfileOut)
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id, completion_percentage=0.0)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return _serialize_profile(profile)


@router.put("/me", response_model=ProfileOut)
def update_my_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()

    for field in (
        "university", "course", "branch", "year", "bio",
        "programming_languages", "frameworks", "databases",
        "ai_ml_skills", "cloud_skills", "cybersecurity_skills",
        "interests", "preferred_domain", "project_duration_weeks",
        "team_size", "budget_tier", "available_resources",
        "difficulty_preference", "research_goals", "career_goals",
    ):
        setattr(profile, field, getattr(payload, field))

    if payload.skills is not None:
        db.query(StudentSkill).filter(StudentSkill.profile_id == profile.id).delete()
        for sk in payload.skills:
            skill_obj = db.query(Skill).filter(Skill.name == sk.name.strip()).first()
            if not skill_obj:
                skill_obj = Skill(name=sk.name.strip(), category=sk.category)
                db.add(skill_obj)
                db.flush()
            db.add(
                StudentSkill(
                    profile_id=profile.id,
                    skill_id=skill_obj.id,
                    proficiency_level=sk.proficiency_level,
                    years_experience=sk.years_experience,
                )
            )

    profile.completion_percentage = _calculate_completion(profile)
    db.commit()
    db.refresh(profile)
    record_audit_log(db, action="PROFILE_UPDATED", resource_type="student_profile", user_id=current_user.id, resource_id=str(profile.id))
    return _serialize_profile(profile)


@router.get("/skills-catalog")
def list_skills_catalog(db: Session = Depends(get_db)):
    return [{"id": str(s.id), "name": s.name, "category": s.category} for s in db.query(Skill).order_by(Skill.category, Skill.name).all()]
