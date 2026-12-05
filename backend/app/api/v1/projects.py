import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ensure_project_access, get_current_user
from app.models.profile import StudentProfile
from app.models.project import (
    Project,
    ProjectComparison,
    ProjectEvaluation,
    ProjectVersion,
)
from app.models.team import MentorAssignment, TeamMember
from app.models.user import User
from app.schemas.project import (
    CompareOut,
    CompareRequest,
    EvaluationOut,
    EvaluationRequest,
    ProjectCreate,
    ProjectGenerateRequest,
    ProjectOut,
    ProjectUpdate,
)
from app.services.audit import record_audit_log
from app.services.project_intelligence import (
    evaluate_project_heuristically,
    generate_project_candidates,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


def _collect_user_skills(db: Session, user_id: uuid.UUID) -> tuple[list[str], int, int]:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        return [], 4, 16
    skills = (
        list(profile.programming_languages or [])
        + list(profile.frameworks or [])
        + list(profile.databases or [])
        + list(profile.ai_ml_skills or [])
        + list(profile.cloud_skills or [])
        + list(profile.cybersecurity_skills or [])
    )
    return list(dict.fromkeys(skills)), profile.team_size, profile.project_duration_weeks


@router.get("", response_model=list[ProjectOut])
def list_projects(
    status_filter: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Project).filter(Project.is_deleted == False)
    if current_user.role == "ADMIN":
        pass
    elif current_user.role in ("FACULTY", "MENTOR"):
        assigned_ids = [
            row.project_id
            for row in db.query(MentorAssignment)
            .filter(MentorAssignment.mentor_id == current_user.id, MentorAssignment.status == "ACTIVE")
            .all()
        ]
        query = query.filter((Project.owner_id == current_user.id) | (Project.id.in_(assigned_ids)))
    else:
        team_ids = [
            row.team_id
            for row in db.query(TeamMember)
            .filter(TeamMember.user_id == current_user.id, TeamMember.status == "ACTIVE")
            .all()
        ]
        query = query.filter((Project.owner_id == current_user.id) | (Project.team_id.in_(team_ids)))

    if status_filter:
        query = query.filter(Project.status == status_filter.upper())
    return query.order_by(Project.updated_at.desc()).offset(skip).limit(limit).all()


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = Project(
        owner_id=current_user.id,
        team_id=payload.team_id,
        title=payload.title,
        problem_statement=payload.problem_statement,
        proposed_solution=payload.proposed_solution,
        target_users=payload.target_users,
        domain=payload.domain,
        required_skills=payload.required_skills,
        technology_stack=payload.technology_stack,
        difficulty=payload.difficulty,
        estimated_duration_weeks=payload.estimated_duration_weeks,
        resource_requirements=payload.resource_requirements,
        innovation_opportunities=payload.innovation_opportunities,
        research_direction=payload.research_direction,
        risks=payload.risks,
        expected_outcome=payload.expected_outcome,
        status="CANDIDATE",
        generation_mode="manual",
    )
    db.add(project)
    db.flush()
    db.add(
        ProjectVersion(
            project_id=project.id,
            version_number=1,
            snapshot={"title": project.title, "domain": project.domain, "status": project.status},
            change_summary="Initial project creation",
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(project)
    record_audit_log(db, action="PROJECT_CREATED", resource_type="project", user_id=current_user.id, resource_id=str(project.id))
    return project


@router.post("/generate")
def generate_projects(
    payload: ProjectGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile_skills, prof_team_size, prof_weeks = _collect_user_skills(db, current_user.id)
    merged_req = payload.model_copy(
        update={
            "skills": payload.skills or profile_skills or ["Python", "React", "PostgreSQL"],
            "team_size": payload.team_size or prof_team_size,
            "duration_weeks": payload.duration_weeks or prof_weeks,
        }
    )
    candidates, mode, error_note = generate_project_candidates(merged_req)
    saved_projects: list[ProjectOut] = []

    for item in candidates:
        proj = Project(
            owner_id=current_user.id,
            title=item["title"],
            problem_statement=item["problem_statement"],
            proposed_solution=item["proposed_solution"],
            target_users=item["target_users"],
            domain=item["domain"],
            required_skills=item["required_skills"],
            technology_stack=item["technology_stack"],
            difficulty=item["difficulty"],
            estimated_duration_weeks=item["estimated_duration_weeks"],
            resource_requirements=item["resource_requirements"],
            innovation_opportunities=item["innovation_opportunities"],
            research_direction=item.get("research_direction"),
            risks=item["risks"],
            expected_outcome=item.get("expected_outcome"),
            status="CANDIDATE",
            generation_mode=mode,
            generation_metadata={"inputs": merged_req.model_dump(), "provider_note": error_note},
        )
        db.add(proj)
        db.flush()
        db.add(
            ProjectVersion(
                project_id=proj.id,
                version_number=1,
                snapshot={"title": proj.title, "generation_mode": mode},
                change_summary=f"Generated via {mode}",
                created_by=current_user.id,
            )
        )
        saved_projects.append(proj)

    db.commit()
    for p in saved_projects:
        db.refresh(p)

    record_audit_log(
        db,
        action="PROJECTS_GENERATED",
        resource_type="project",
        user_id=current_user.id,
        details={"count": len(saved_projects), "mode": mode},
    )
    return {
        "projects": [ProjectOut.model_validate(p) for p in saved_projects],
        "generation_mode": mode,
        "provider_note": error_note,
    }


@router.post("/evaluate", response_model=EvaluationOut)
def evaluate_project(
    payload: EvaluationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=False)
    skills, team_size, avail_weeks = _collect_user_skills(db, project.owner_id)
    result = evaluate_project_heuristically(
        project=project,
        student_skills=skills,
        team_size=team_size,
        available_weeks=avail_weeks,
        custom_weights=payload.weights,
    )
    ev = ProjectEvaluation(
        project_id=project.id,
        evaluator_id=current_user.id,
        overall_score=result["overall_score"],
        weights=result["weights"],
        criterion_scores=result["criterion_scores"],
        explanations=result["explanations"],
        evidence_summary=result["evidence_summary"],
        confidence=result["confidence"],
        limitations=result["limitations"],
        scoring_method=result["scoring_method"],
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


@router.get("/compare", response_model=list[CompareOut])
def list_comparisons(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(ProjectComparison)
        .filter(ProjectComparison.user_id == current_user.id)
        .order_by(ProjectComparison.created_at.desc())
        .limit(20)
        .all()
    )


@router.post("/compare", response_model=CompareOut)
def compare_projects(
    payload: CompareRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    unique_ids = list(dict.fromkeys(payload.project_ids))
    if len(unique_ids) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide at least 2 distinct project IDs")

    skills, team_size, avail_weeks = _collect_user_skills(db, current_user.id)
    matrix: dict[str, dict] = {}
    best_id: str | None = None
    best_score = -1.0
    used_weights: dict[str, float] = {}

    for pid in unique_ids:
        proj = ensure_project_access(db, pid, current_user, require_write=False)
        ev = evaluate_project_heuristically(proj, skills, team_size, avail_weeks, payload.weights)
        used_weights = ev["weights"]
        matrix[str(proj.id)] = {
            "project_id": str(proj.id),
            "title": proj.title,
            "domain": proj.domain,
            "difficulty": proj.difficulty,
            "overall_score": ev["overall_score"],
            "criterion_scores": ev["criterion_scores"],
            "confidence": ev["confidence"],
            "scoring_method": ev["scoring_method"],
        }
        if ev["overall_score"] > best_score:
            best_score = ev["overall_score"]
            best_id = str(proj.id)

    rationale = (
        f"'{matrix[best_id]['title']}' achieved the highest weighted heuristic score ({best_score}/100) "
        f"across {len(unique_ids)} evaluated candidates. Review individual trade-offs before final selection."
        if best_id
        else None
    )
    comp = ProjectComparison(
        user_id=current_user.id,
        title=payload.title,
        project_ids=[str(pid) for pid in unique_ids],
        weights=used_weights,
        comparison_matrix=matrix,
        recommended_project_id=best_id,
        rationale=rationale,
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return comp


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return ensure_project_access(db, project_id, current_user, require_write=False)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, project_id, current_user, require_write=True)
    updates = payload.model_dump(exclude_unset=True, exclude={"change_summary"})
    for k, v in updates.items():
        setattr(project, k, v)

    latest_ver = (
        db.query(ProjectVersion)
        .filter(ProjectVersion.project_id == project.id)
        .order_by(ProjectVersion.version_number.desc())
        .first()
    )
    next_ver = (latest_ver.version_number + 1) if latest_ver else 1
    db.add(
        ProjectVersion(
            project_id=project.id,
            version_number=next_ver,
            snapshot={"title": project.title, "status": project.status, "updated_fields": list(updates.keys())},
            change_summary=payload.change_summary or "Project updated",
            created_by=current_user.id,
        )
    )
    db.commit()
    db.refresh(project)
    return project


@router.post("/{project_id}/select", response_model=ProjectOut)
def select_project(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, project_id, current_user, require_write=True)
    db.query(Project).filter(Project.owner_id == project.owner_id, Project.id != project.id).update({"is_selected": False})
    project.is_selected = True
    if project.status == "CANDIDATE":
        project.status = "ACTIVE"
    db.commit()
    db.refresh(project)
    record_audit_log(db, action="PROJECT_SELECTED", resource_type="project", user_id=current_user.id, resource_id=str(project.id))
    return project


@router.post("/{project_id}/complete", response_model=ProjectOut)
def complete_project(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, project_id, current_user, require_write=True)
    project.status = "COMPLETED"
    db.commit()
    db.refresh(project)
    record_audit_log(db, action="PROJECT_COMPLETED", resource_type="project", user_id=current_user.id, resource_id=str(project.id))
    return project


@router.get("/{project_id}/evaluations", response_model=list[EvaluationOut])
def get_project_evaluations(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return (
        db.query(ProjectEvaluation)
        .filter(ProjectEvaluation.project_id == project_id)
        .order_by(ProjectEvaluation.created_at.desc())
        .all()
    )
