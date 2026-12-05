import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token, ensure_project_access, get_current_user, require_roles
from app.core.websocket import ws_manager
from app.models.intelligence import EvidenceItem, RiskAssessment, SecurityAssessment
from app.models.profile import StudentProfile
from app.models.project import Project, ProjectEvaluation
from app.models.team import Feedback, MentorAssignment, Milestone, Task, Team
from app.models.user import AuditLog, PlatformConfig, User
from app.schemas.auth import AuditLogOut

analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])
admin_router = APIRouter(prefix="/admin", tags=["Admin"])
ws_router = APIRouter(tags=["WebSockets"])


@analytics_router.get("/dashboard")
def get_role_dashboard_analytics(
    project_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns real database-backed analytics scoped to the current user's role.
    Never fabricates user metrics.
    """
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()

    if current_user.role == "ADMIN":
        total_users = db.query(User).filter(User.is_deleted == False).count()
        total_projects = db.query(Project).filter(Project.is_deleted == False).count()
        total_teams = db.query(Team).filter(Team.is_deleted == False).count()
        total_tasks = db.query(Task).filter(Task.is_deleted == False).count()
        role_counts = dict(
            db.query(User.role, func.count(User.id)).filter(User.is_deleted == False).group_by(User.role).all()
        )
        return {
            "scope": "ADMIN",
            "data_provenance": "live_database_aggregates",
            "totals": {
                "users": total_users,
                "projects": total_projects,
                "teams": total_teams,
                "tasks": total_tasks,
            },
            "role_distribution": [{"role": k, "count": v} for k, v in role_counts.items()],
        }

    if current_user.role in ("FACULTY", "MENTOR"):
        assigned_ids = [
            a.project_id
            for a in db.query(MentorAssignment)
            .filter(MentorAssignment.mentor_id == current_user.id, MentorAssignment.status == "ACTIVE")
            .all()
        ]
        projects = db.query(Project).filter(Project.id.in_(assigned_ids), Project.is_deleted == False).all()
        milestones = db.query(Milestone).filter(Milestone.project_id.in_(assigned_ids)).all() if assigned_ids else []
        pending_approvals = sum(1 for m in milestones if m.status in ("SUBMITTED", "IN_PROGRESS", "DELAYED"))
        approved_milestones = sum(1 for m in milestones if m.status == "APPROVED")
        return {
            "scope": current_user.role,
            "data_provenance": "live_database_aggregates",
            "totals": {
                "assigned_projects": len(projects),
                "total_milestones": len(milestones),
                "pending_approvals": pending_approvals,
                "approved_milestones": approved_milestones,
            },
            "projects_summary": [
                {"id": str(p.id), "title": p.title, "status": p.status, "domain": p.domain} for p in projects
            ],
        }

    # STUDENT or TEAM_MEMBER
    projects = db.query(Project).filter(Project.owner_id == current_user.id, Project.is_deleted == False).all()
    target_project = None
    if project_id:
        target_project = ensure_project_access(db, project_id, current_user, require_write=False)
    else:
        target_project = next((p for p in projects if p.is_selected), projects[0] if projects else None)

    task_distribution = {"TODO": 0, "IN_PROGRESS": 0, "REVIEW": 0, "DONE": 0}
    milestone_stats = {"total": 0, "approved": 0, "delayed": 0}
    evidence_count = 0
    latest_eval = None
    latest_sec = None
    latest_risk = None

    if target_project:
        tasks = db.query(Task).filter(Task.project_id == target_project.id, Task.is_deleted == False).all()
        for t in tasks:
            task_distribution[t.status] = task_distribution.get(t.status, 0) + 1
        milestones = db.query(Milestone).filter(Milestone.project_id == target_project.id).all()
        milestone_stats = {
            "total": len(milestones),
            "approved": sum(1 for m in milestones if m.status == "APPROVED"),
            "delayed": sum(1 for m in milestones if m.status == "DELAYED"),
        }
        evidence_count = db.query(EvidenceItem).filter(EvidenceItem.project_id == target_project.id).count()
        latest_eval = (
            db.query(ProjectEvaluation)
            .filter(ProjectEvaluation.project_id == target_project.id)
            .order_by(ProjectEvaluation.created_at.desc())
            .first()
        )
        latest_sec = (
            db.query(SecurityAssessment)
            .filter(SecurityAssessment.project_id == target_project.id)
            .order_by(SecurityAssessment.created_at.desc())
            .first()
        )
        latest_risk = (
            db.query(RiskAssessment)
            .filter(RiskAssessment.project_id == target_project.id)
            .order_by(RiskAssessment.created_at.desc())
            .first()
        )

    total_tasks = sum(task_distribution.values())
    progress_pct = round((task_distribution["DONE"] / total_tasks) * 100.0, 1) if total_tasks > 0 else 0.0

    return {
        "scope": current_user.role,
        "data_provenance": "live_database_aggregates",
        "profile_completion": profile.completion_percentage if profile else 0.0,
        "project_count": len(projects),
        "active_project": {
            "id": str(target_project.id),
            "title": target_project.title,
            "status": target_project.status,
            "domain": target_project.domain,
            "progress_pct": progress_pct,
        }
        if target_project
        else None,
        "task_distribution": [{"status": k, "count": v} for k, v in task_distribution.items()],
        "milestone_stats": milestone_stats,
        "evidence_count": evidence_count,
        "latest_evaluation_score": latest_eval.overall_score if latest_eval else None,
        "latest_security_score": latest_sec.score if latest_sec else None,
        "latest_risk_level": latest_risk.risk_level if latest_risk else None,
    }


@admin_router.get("/audit-logs", response_model=list[AuditLogOut])
def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("ADMIN")),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()


@admin_router.get("/configs")
def list_platform_configs(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("ADMIN")),
):
    rows = db.query(PlatformConfig).all()
    return [{"id": str(r.id), "key": r.key, "value": r.value, "description": r.description} for r in rows]


@admin_router.put("/configs/{key}")
def upsert_platform_config(
    key: str,
    value: dict,
    description: str | None = None,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("ADMIN")),
):
    row = db.query(PlatformConfig).filter(PlatformConfig.key == key).first()
    if row:
        row.value = value
        if description is not None:
            row.description = description
    else:
        row = PlatformConfig(key=key, value=value, description=description)
        db.add(row)
    db.commit()
    return {"key": row.key, "value": row.value, "description": row.description}


@ws_router.websocket("/ws/{project_id}")
async def project_websocket(websocket: WebSocket, project_id: str, token: str = Query(default="")):
    if not token:
        await websocket.close(code=4001)
        return
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub", "anonymous")
    except Exception:
        await websocket.close(code=4001)
        return

    await ws_manager.connect(websocket, user_id=user_id, project_id=project_id)
    try:
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text('{"event":"pong"}')
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, user_id=user_id, project_id=project_id)
