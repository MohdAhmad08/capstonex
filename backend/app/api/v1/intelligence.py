import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ensure_project_access, get_current_user, require_roles
from app.models.intelligence import (
    EvidenceItem,
    GitHubActivity,
    GitHubConnection,
    RiskAssessment,
    SecurityAssessment,
    SecurityFinding,
)
from app.models.profile import StudentProfile
from app.models.project import Project, ProjectArchitecture, ProjectEvaluation, Roadmap
from app.models.team import Feedback, MentorAssignment, Milestone, Task, Team, TeamMember
from app.models.user import AuditLog, User
from app.schemas.intelligence import (
    GitHubActivityOut,
    GitHubConnectRequest,
    GitHubConnectionOut,
    RiskAssessmentOut,
    SecurityAssessmentOut,
    SecurityFindingOut,
    SecurityFindingUpdate,
    SecurityScanRequest,
)
from app.services.audit import record_audit_log
from app.services.github_service import fetch_github_repo_snapshot, parse_github_repo
from app.services.risk_engine import analyze_project_risks
from app.services.security_engine import run_security_assessment

github_router = APIRouter(prefix="/github", tags=["GitHub Integration"])
security_router = APIRouter(prefix="/security", tags=["Cybersecurity Assessment"])
risks_router = APIRouter(prefix="/risks", tags=["AI Risk Engine"])
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _serialize_github(db: Session, conn: GitHubConnection) -> GitHubConnectionOut:
    acts = (
        db.query(GitHubActivity)
        .filter(GitHubActivity.connection_id == conn.id)
        .order_by(GitHubActivity.created_at.desc())
        .all()
    )
    return GitHubConnectionOut(
        id=conn.id,
        project_id=conn.project_id,
        repo_owner=conn.repo_owner,
        repo_name=conn.repo_name,
        repo_url=conn.repo_url,
        default_branch=conn.default_branch,
        is_private=conn.is_private,
        stars_count=conn.stars_count,
        forks_count=conn.forks_count,
        open_issues_count=conn.open_issues_count,
        repo_metadata=conn.repo_metadata,
        last_synced_at=conn.last_synced_at,
        activities=[GitHubActivityOut.model_validate(a) for a in acts],
    )


@github_router.post("/connect", response_model=GitHubConnectionOut)
def connect_github_repo(
    payload: GitHubConnectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    owner, repo = parse_github_repo(payload.repo_url)
    snapshot = fetch_github_repo_snapshot(owner, repo)

    conn = db.query(GitHubConnection).filter(GitHubConnection.project_id == project.id).first()
    if not conn:
        conn = GitHubConnection(project_id=project.id, connected_by=current_user.id, repo_owner=owner, repo_name=repo, repo_url=snapshot["repo_url"])
        db.add(conn)
        db.flush()

    conn.repo_owner = owner
    conn.repo_name = repo
    conn.repo_url = snapshot["repo_url"]
    conn.default_branch = snapshot["default_branch"]
    conn.is_private = snapshot["is_private"]
    conn.stars_count = snapshot["stars_count"]
    conn.forks_count = snapshot["forks_count"]
    conn.open_issues_count = snapshot["open_issues_count"]
    conn.repo_metadata = snapshot["repo_metadata"]
    conn.last_synced_at = datetime.now(timezone.utc)

    db.query(GitHubActivity).filter(GitHubActivity.connection_id == conn.id).delete()
    for act in snapshot["activities"]:
        db.add(GitHubActivity(connection_id=conn.id, **act))

    db.commit()
    db.refresh(conn)
    record_audit_log(db, action="GITHUB_CONNECTED", resource_type="project", user_id=current_user.id, resource_id=str(project.id), details={"repo": f"{owner}/{repo}"})
    return _serialize_github(db, conn)


@github_router.get("/{project_id}", response_model=GitHubConnectionOut | None)
def get_github_connection(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    conn = db.query(GitHubConnection).filter(GitHubConnection.project_id == project_id).first()
    if not conn:
        return None
    return _serialize_github(db, conn)


@github_router.post("/{project_id}/sync", response_model=GitHubConnectionOut)
def sync_github_connection(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_project_access(db, project_id, current_user, require_write=True)
    conn = db.query(GitHubConnection).filter(GitHubConnection.project_id == project_id).first()
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No GitHub repository connected")

    snapshot = fetch_github_repo_snapshot(conn.repo_owner, conn.repo_name)
    conn.stars_count = snapshot["stars_count"]
    conn.forks_count = snapshot["forks_count"]
    conn.open_issues_count = snapshot["open_issues_count"]
    conn.repo_metadata = snapshot["repo_metadata"]
    conn.last_synced_at = datetime.now(timezone.utc)
    db.query(GitHubActivity).filter(GitHubActivity.connection_id == conn.id).delete()
    for act in snapshot["activities"]:
        db.add(GitHubActivity(connection_id=conn.id, **act))
    db.commit()
    db.refresh(conn)
    return _serialize_github(db, conn)


@security_router.post("/scan", response_model=SecurityAssessmentOut)
def run_project_security_scan(
    payload: SecurityScanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    arch = db.query(ProjectArchitecture).filter(ProjectArchitecture.project_id == project.id).order_by(ProjectArchitecture.version.desc()).first()
    has_gh = db.query(GitHubConnection).filter(GitHubConnection.project_id == project.id).first() is not None

    result = run_security_assessment(
        project=project,
        architecture=arch,
        has_github=has_gh,
        run_local_bandit=payload.run_local_bandit,
    )
    assessment = SecurityAssessment(
        project_id=project.id,
        triggered_by=current_user.id,
        overall_risk_level=result["overall_risk_level"],
        score=result["score"],
        assets=result["assets"],
        threats=result["threats"],
        controls=result["controls"],
        tools_executed=result["tools_executed"],
        tools_unavailable=result["tools_unavailable"],
        summary=result["summary"],
    )
    db.add(assessment)
    db.flush()

    for f in result["findings"]:
        db.add(SecurityFinding(assessment_id=assessment.id, **f))
    db.commit()
    db.refresh(assessment)
    record_audit_log(db, action="SECURITY_ASSESSMENT_RUN", resource_type="security_assessment", user_id=current_user.id, resource_id=str(assessment.id))
    return assessment


@security_router.get("/{project_id}", response_model=list[SecurityAssessmentOut])
def get_security_assessments(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return (
        db.query(SecurityAssessment)
        .filter(SecurityAssessment.project_id == project_id)
        .order_by(SecurityAssessment.created_at.desc())
        .all()
    )


@security_router.patch("/findings/{finding_id}", response_model=SecurityFindingOut)
def update_finding_status(
    finding_id: uuid.UUID,
    payload: SecurityFindingUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    finding = db.query(SecurityFinding).filter(SecurityFinding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security finding not found")
    assessment = db.query(SecurityAssessment).filter(SecurityAssessment.id == finding.assessment_id).first()
    ensure_project_access(db, assessment.project_id, current_user, require_write=True)
    finding.remediation_status = payload.remediation_status
    db.commit()
    db.refresh(finding)
    return finding


@risks_router.post("/{project_id}/analyze", response_model=RiskAssessmentOut)
def run_risk_analysis(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = ensure_project_access(db, project_id, current_user, require_write=False)
    tasks = db.query(Task).filter(Task.project_id == project.id, Task.is_deleted == False).all()
    milestones = db.query(Milestone).filter(Milestone.project_id == project.id).all()
    feedback_list = db.query(Feedback).filter(Feedback.project_id == project.id).all()
    team_members = db.query(TeamMember).filter(TeamMember.team_id == project.team_id).all() if project.team_id else []
    gh = db.query(GitHubConnection).filter(GitHubConnection.project_id == project.id).first()
    gh_acts = db.query(GitHubActivity).filter(GitHubActivity.connection_id == gh.id).all() if gh else []
    latest_sec = db.query(SecurityAssessment).filter(SecurityAssessment.project_id == project.id).order_by(SecurityAssessment.created_at.desc()).first()
    sec_findings = latest_sec.findings if latest_sec else []

    res = analyze_project_risks(
        project=project,
        tasks=tasks,
        milestones=milestones,
        feedback_list=feedback_list,
        team_members=team_members,
        github_conn=gh,
        github_activities=gh_acts,
        open_security_findings=sec_findings,
    )
    ra = RiskAssessment(project_id=project.id, **res)
    db.add(ra)
    db.commit()
    db.refresh(ra)
    return ra


@risks_router.get("/{project_id}", response_model=list[RiskAssessmentOut])
def get_risk_history(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return (
        db.query(RiskAssessment)
        .filter(RiskAssessment.project_id == project_id)
        .order_by(RiskAssessment.created_at.desc())
        .all()
    )


@analytics_router.get("/dashboard")
def get_role_analytics(
    project_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Computes genuine analytics directly from persisted PostgreSQL/SQLite records.
    Never fabricates metrics; marks sample_mode only when user has demo emails.
    """
    is_demo = current_user.email.endswith("@capstonex.ai")

    if current_user.role == "ADMIN":
        total_users = db.query(User).filter(User.is_deleted == False).count()
        total_projects = db.query(Project).filter(Project.is_deleted == False).count()
        total_teams = db.query(Team).filter(Team.is_deleted == False).count()
        total_tasks = db.query(Task).filter(Task.is_deleted == False).count()
        done_tasks = db.query(Task).filter(Task.is_deleted == False, Task.status == "DONE").count()
        total_audits = db.query(AuditLog).count()
        role_dist = {}
        for role_name in ("STUDENT", "TEAM_MEMBER", "FACULTY", "MENTOR", "ADMIN"):
            role_dist[role_name] = db.query(User).filter(User.is_deleted == False, User.role == role_name).count()
        return {
            "scope": "ADMIN",
            "is_demo_account": is_demo,
            "summary": {
                "total_users": total_users,
                "total_projects": total_projects,
                "total_teams": total_teams,
                "total_tasks": total_tasks,
                "done_tasks": done_tasks,
                "audit_logs_count": total_audits,
            },
            "role_distribution": [{"role": k, "count": v} for k, v in role_dist.items()],
        }

    # Resolve target projects accessible to this user
    if project_id:
        proj = ensure_project_access(db, project_id, current_user, require_write=False)
        projects = [proj]
    elif current_user.role in ("FACULTY", "MENTOR"):
        pids = [a.project_id for a in db.query(MentorAssignment).filter(MentorAssignment.mentor_id == current_user.id).all()]
        projects = db.query(Project).filter(Project.id.in_(pids), Project.is_deleted == False).all()
    else:
        tids = [tm.team_id for tm in db.query(TeamMember).filter(TeamMember.user_id == current_user.id).all()]
        projects = db.query(Project).filter(
            Project.is_deleted == False,
            (Project.owner_id == current_user.id) | (Project.team_id.in_(tids)),
        ).all()

    selected_project = next((p for p in projects if p.is_selected), projects[0] if projects else None)
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()

    task_dist = {"TODO": 0, "IN_PROGRESS": 0, "REVIEW": 0, "DONE": 0}
    milestone_dist = {"PLANNED": 0, "IN_PROGRESS": 0, "SUBMITTED": 0, "APPROVED": 0, "DELAYED": 0, "CHANGES_REQUESTED": 0}
    evidence_count = 0
    latest_eval_scores = {}
    latest_risk = None
    latest_sec = None

    if selected_project:
        for t in db.query(Task).filter(Task.project_id == selected_project.id, Task.is_deleted == False).all():
            task_dist[t.status] = task_dist.get(t.status, 0) + 1
        for m in db.query(Milestone).filter(Milestone.project_id == selected_project.id).all():
            milestone_dist[m.status] = milestone_dist.get(m.status, 0) + 1
        evidence_count = db.query(EvidenceItem).filter(EvidenceItem.project_id == selected_project.id).count()
        ev = db.query(ProjectEvaluation).filter(ProjectEvaluation.project_id == selected_project.id).order_by(ProjectEvaluation.created_at.desc()).first()
        if ev:
            latest_eval_scores = ev.criterion_scores
        ra = db.query(RiskAssessment).filter(RiskAssessment.project_id == selected_project.id).order_by(RiskAssessment.created_at.desc()).first()
        if ra:
            latest_risk = {"score": ra.overall_risk_score, "level": ra.risk_level, "items": ra.risk_items}
        sa = db.query(SecurityAssessment).filter(SecurityAssessment.project_id == selected_project.id).order_by(SecurityAssessment.created_at.desc()).first()
        if sa:
            latest_sec = {"score": sa.score, "level": sa.overall_risk_level, "findings_count": len(sa.findings)}

    total_tasks = sum(task_dist.values())
    progress_pct = round((task_dist["DONE"] / total_tasks) * 100.0, 1) if total_tasks > 0 else 0.0

    return {
        "scope": current_user.role,
        "is_demo_account": is_demo,
        "profile_completion": profile.completion_percentage if profile else 0.0,
        "projects_count": len(projects),
        "selected_project": {
            "id": str(selected_project.id),
            "title": selected_project.title,
            "status": selected_project.status,
            "domain": selected_project.domain,
        } if selected_project else None,
        "progress_percentage": progress_pct,
        "task_distribution": [{"status": k, "count": v} for k, v in task_dist.items()],
        "milestone_distribution": [{"status": k, "count": v} for k, v in milestone_dist.items() if v > 0],
        "evaluation_breakdown": [{"criterion": k, "score": v} for k, v in latest_eval_scores.items()],
        "evidence_count": evidence_count,
        "latest_risk": latest_risk,
        "latest_security": latest_sec,
    }
