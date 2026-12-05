import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.profile import Skill, StudentProfile, StudentSkill
from app.models.user import User
from app.schemas.auth import UserOut, UserRoleUpdate
from app.schemas.profile import ProfileOut, ProfileUpdate, StudentSkillOut
from app.services.audit import record_audit_log

users_router = APIRouter(prefix="/users", tags=["Users"])
profiles_router = APIRouter(prefix="/profiles", tags=["Student Profiles"])


@users_router.get("", response_model=list[UserOut])
def list_users(
    role: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("ADMIN")),
):
    query = db.query(User).filter(User.is_deleted == False)
    if role:
        query = query.filter(User.role == role.upper())
    return query.order_by(User.created_at.desc()).offset(skip).limit(limit).all()


@users_router.get("/mentors-directory", response_model=list[UserOut])
def list_mentors_and_faculty(
    db: Session = Depends(get_db),
    _current: User = Depends(get_current_user),
):
    return (
        db.query(User)
        .filter(User.is_deleted == False, User.is_active == True, User.role.in_(["FACULTY", "MENTOR"]))
        .order_by(User.full_name.asc())
        .all()
    )


@users_router.patch("/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: uuid.UUID,
    payload: UserRoleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("ADMIN")),
):
    user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    record_audit_log(
        db,
        action="ADMIN_UPDATE_USER_ROLE",
        resource_type="user",
        user_id=admin.id,
        resource_id=str(user.id),
        details={"new_role": user.role, "is_active": user.is_active},
    )
    return user


def _compute_completion(profile: StudentProfile) -> float:
    checks = [
        bool(profile.university),
        bool(profile.course),
        bool(profile.branch),
        bool(profile.year),
        len(profile.programming_languages or []) > 0,
        len(profile.frameworks or []) > 0 or len(profile.databases or []) > 0,
        len(profile.ai_ml_skills or []) > 0 or len(profile.cloud_skills or []) > 0 or len(profile.cybersecurity_skills or []) > 0,
        len(profile.interests or []) > 0,
        bool(profile.preferred_domain),
        bool(profile.research_goals or profile.career_goals),
    ]
    return round((sum(1 for c in checks if c) / len(checks)) * 100.0, 1)


def _serialize_profile(profile: StudentProfile) -> ProfileOut:
    skills_out = [
        StudentSkillOut(
            id=ss.id,
            skill_name=ss.skill.name,
            category=ss.skill.category,
            proficiency_level=ss.proficiency_level,
            years_experience=ss.years_experience,
        )
        for ss in profile.student_skills
        if ss.skill is not None
    ]
    return ProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        university=profile.university,
        course=profile.course,
        branch=profile.branch,
        year=profile.year,
        bio=profile.bio,
        programming_languages=profile.programming_languages,
        frameworks=profile.frameworks,
        databases=profile.databases,
        ai_ml_skills=profile.ai_ml_skills,
        cloud_skills=profile.cloud_skills,
        cybersecurity_skills=profile.cybersecurity_skills,
        interests=profile.interests,
        preferred_domain=profile.preferred_domain,
        project_duration_weeks=profile.project_duration_weeks,
        team_size=profile.team_size,
        budget_tier=profile.budget_tier,
        available_resources=profile.available_resources,
        difficulty_preference=profile.difficulty_preference,
        research_goals=profile.research_goals,
        career_goals=profile.career_goals,
        completion_percentage=profile.completion_percentage,
        skills=skills_out,
        updated_at=profile.updated_at,
    )


@profiles_router.get("/me", response_model=ProfileOut)
def get_my_profile(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id, completion_percentage=0.0)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return _serialize_profile(profile)


@profiles_router.put("/me", response_model=ProfileOut)
def update_my_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()

    update_fields = payload.model_dump(exclude={"skills"})
    for key, val in update_fields.items():
        setattr(profile, key, val)

    if payload.skills is not None:
        db.query(StudentSkill).filter(StudentSkill.profile_id == profile.id).delete()
        for sk in payload.skills:
            skill_row = db.query(Skill).filter(Skill.name == sk.name.strip()).first()
            if not skill_row:
                skill_row = Skill(name=sk.name.strip(), category=sk.category)
                db.add(skill_row)
                db.flush()
            db.add(
                StudentSkill(
                    profile_id=profile.id,
                    skill_id=skill_row.id,
                    proficiency_level=sk.proficiency_level,
                    years_experience=sk.years_experience,
                )
            )

    profile.completion_percentage = _compute_completion(profile)
    db.commit()
    db.refresh(profile)
    record_audit_log(db, action="PROFILE_UPDATED", resource_type="student_profile", user_id=current_user.id, resource_id=str(profile.id))
    return _serialize_profile(profile)
