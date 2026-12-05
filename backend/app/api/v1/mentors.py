import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ensure_project_access, get_current_user
from app.core.websocket import ws_manager
from app.models.intelligence import GitHubConnection, RiskAssessment
from app.models.project import Project
from app.models.team import Feedback, MentorAssignment, Milestone, Task, TeamMember
from app.models.user import User
from app.schemas.team import FeedbackCreate, FeedbackOut, MentorInviteRequest
from app.services.audit import create_notification, record_audit_log

mentors_router = APIRouter(prefix="/mentors", tags=["Faculty & Mentors"])
feedback_router = APIRouter(prefix="/feedback", tags=["Mentor Feedback"])


@mentors_router.get("/directory")
def list_available_mentors(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    users = (
        db.query(User)
        .filter(User.is_deleted == False, User.is_active == True, User.role.in_(["FACULTY", "MENTOR"]))
        .order_by(User.full_name.asc())
        .all()
    )
    return [{"id": str(u.id), "full_name": u.full_name, "email": u.email, "role": u.role} for u in users]


@mentors_router.post("/invite", status_code=status.HTTP_201_CREATED)
def invite_mentor(
    payload: MentorInviteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    mentor = db.query(User).filter(
        User.email == payload.mentor_email.lower().strip(),
        User.is_deleted == False,
    ).first()
    if not mentor or mentor.role not in ("FACULTY", "MENTOR", "ADMIN"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active FACULTY or MENTOR user found with that email")

    existing = db.query(MentorAssignment).filter(
        MentorAssignment.project_id == project.id,
        MentorAssignment.mentor_id == mentor.id,
    ).first()
    if existing:
        existing.status = "ACTIVE"
        existing.mentor_role = payload.mentor_role
    else:
        db.add(
            MentorAssignment(
                project_id=project.id,
                mentor_id=mentor.id,
                assigned_by=current_user.id,
                mentor_role=payload.mentor_role,
                status="ACTIVE",
            )
        )
    db.commit()
    create_notification(
        db,
        user_id=mentor.id,
        title="Assigned to Capstone Project",
        message=f"You have been assigned to review '{project.title}'.",
        category="TEAM",
        link="/faculty",
    )
    record_audit_log(db, action="MENTOR_INVITED", resource_type="project", user_id=current_user.id, resource_id=str(project.id), details={"mentor_id": str(mentor.id)})
    return {"message": f"{mentor.full_name} assigned to project", "mentor_id": str(mentor.id)}


@mentors_router.get("/project/{project_id}")
def list_project_mentors(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    rows = db.query(MentorAssignment).filter(MentorAssignment.project_id == project_id).all()
    out = []
    for r in rows:
        u = db.query(User).filter(User.id == r.mentor_id).first()
        if u:
            out.append({"assignment_id": str(r.id), "mentor_id": str(u.id), "full_name": u.full_name, "email": u.email, "mentor_role": r.mentor_role, "status": r.status})
    return out


@mentors_router.get("/assigned-projects")
def get_assigned_projects_overview(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role == "ADMIN":
        projects = db.query(Project).filter(Project.is_deleted == False).all()
    elif current_user.role in ("FACULTY", "MENTOR"):
        assigned_ids = [
            a.project_id
            for a in db.query(MentorAssignment)
            .filter(MentorAssignment.mentor_id == current_user.id, MentorAssignment.status == "ACTIVE")
            .all()
        ]
        projects = db.query(Project).filter(Project.id.in_(assigned_ids), Project.is_deleted == False).all()
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Faculty, Mentor, or Admin role required")

    overview = []
    for p in projects:
        tasks = db.query(Task).filter(Task.project_id == p.id, Task.is_deleted == False).all()
        done_tasks = sum(1 for t in tasks if t.status == "DONE")
        milestones = db.query(Milestone).filter(Milestone.project_id == p.id).all()
        approved_ms = sum(1 for m in milestones if m.status == "APPROVED")
        latest_risk = db.query(RiskAssessment).filter(RiskAssessment.project_id == p.id).order_by(RiskAssessment.created_at.desc()).first()
        gh = db.query(GitHubConnection).filter(GitHubConnection.project_id == p.id).first()
        team_count = db.query(TeamMember).filter(TeamMember.team_id == p.team_id).count() if p.team_id else 1
        overview.append(
            {
                "project_id": str(p.id),
                "title": p.title,
                "domain": p.domain,
                "status": p.status,
                "team_members_count": team_count,
                "total_tasks": len(tasks),
                "done_tasks": done_tasks,
                "total_milestones": len(milestones),
                "approved_milestones": approved_ms,
                "pending_milestones": sum(1 for m in milestones if m.status == "SUBMITTED"),
                "risk_level": latest_risk.risk_level if latest_risk else "UNASSESSED",
                "github_repo": f"{gh.repo_owner}/{gh.repo_name}" if gh else None,
            }
        )
    return overview


@feedback_router.get("", response_model=list[FeedbackOut])
def list_feedback(
    project_id: uuid.UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    items = db.query(Feedback).filter(Feedback.project_id == project_id).order_by(Feedback.created_at.desc()).all()
    out = []
    for f in items:
        au = db.query(User).filter(User.id == f.author_id).first()
        out.append(
            FeedbackOut(
                id=f.id,
                project_id=f.project_id,
                author_id=f.author_id,
                author_name=au.full_name if au else "Reviewer",
                author_role=au.role if au else None,
                milestone_id=f.milestone_id,
                category=f.category,
                rating=f.rating,
                content=f.content,
                is_resolved=f.is_resolved,
                created_at=f.created_at,
            )
        )
    return out


@feedback_router.post("", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=False)
    fb = Feedback(
        project_id=project.id,
        author_id=current_user.id,
        milestone_id=payload.milestone_id,
        category=payload.category.upper(),
        rating=payload.rating,
        content=payload.content.strip(),
        is_resolved=False,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)

    if project.owner_id != current_user.id:
        create_notification(
            db,
            user_id=project.owner_id,
            title="New Mentor Feedback",
            message=f"{current_user.full_name} posted {fb.category} feedback on '{project.title}'.",
            category="FEEDBACK",
            link=f"/projects/{project.id}",
        )
    await ws_manager.broadcast_to_project(
        str(project.id),
        "FEEDBACK_ADDED",
        {"feedback_id": str(fb.id), "category": fb.category, "author": current_user.full_name},
    )
    return FeedbackOut(
        id=fb.id,
        project_id=fb.project_id,
        author_id=fb.author_id,
        author_name=current_user.full_name,
        author_role=current_user.role,
        milestone_id=fb.milestone_id,
        category=fb.category,
        rating=fb.rating,
        content=fb.content,
        is_resolved=fb.is_resolved,
        created_at=fb.created_at,
    )


@feedback_router.patch("/{feedback_id}/resolve", response_model=FeedbackOut)
def resolve_feedback(
    feedback_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback not found")
    ensure_project_access(db, fb.project_id, current_user, require_write=False)
    fb.is_resolved = True
    db.commit()
    db.refresh(fb)
    au = db.query(User).filter(User.id == fb.author_id).first()
    return FeedbackOut(
        id=fb.id,
        project_id=fb.project_id,
        author_id=fb.author_id,
        author_name=au.full_name if au else "Reviewer",
        author_role=au.role if au else None,
        milestone_id=fb.milestone_id,
        category=fb.category,
        rating=fb.rating,
        content=fb.content,
        is_resolved=fb.is_resolved,
        created_at=fb.created_at,
    )
