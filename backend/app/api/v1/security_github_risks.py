import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ensure_project_access, get_current_user
from app.models.intelligence import (
    GitHubActivity,
    GitHubConnection,
    RiskAssessment,
    SecurityAssessment,
    SecurityFinding,
)
from app.models.project import ProjectArchitecture
from app.models.team import Feedback, Milestone, Task
from app.models.user import User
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
from app.services.github_service import fetch_github_repository_snapshot, parse_github_repo_url
from app.services.risk_engine import analyze_project_risks
from app.services.security_engine import run_security_assessment

security_router = APIRouter(prefix="/security", tags=["Cybersecurity Assessment"])
github_router = APIRouter(prefix="/github", tags=["GitHub Integration"])
risks_router = APIRouter(prefix="/risks", tags=["AI Risk Engine"])


@security_router.post("/scan", response_model=SecurityAssessmentOut)
def trigger_security_scan(
    payload: SecurityScanRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    arch = (
        db.query(ProjectArchitecture)
        .filter(ProjectArchitecture.project_id == project.id)
        .order_by(ProjectArchitecture.version.desc())
        .first()
    )

    result = run_security_assessment(
        project=project,
        architecture=arch,
        run_local_bandit=payload.run_local_bandit,
        target_subpath=payload.target_subpath,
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
        db.add(
            SecurityFinding(
                assessment_id=assessment.id,
                category=f["category"],
                issue=f["issue"][:255],
                severity=f["severity"],
                evidence=f["evidence"],
                affected_component=f["affected_component"][:180],
                recommendation=f["recommendation"],
                remediation_status="OPEN",
                source_tool=f["source_tool"],
            )
        )
    db.commit()
    db.refresh(assessment)
    record_audit_log(db, action="SECURITY_ASSESSMENT_RUN", resource_type="security_assessment", user_id=current_user.id, resource_id=str(assessment.id))
    return assessment


@security_router.get("", response_model=list[SecurityAssessmentOut])
def list_security_assessments(
    project_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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


def _serialize_github_conn(db: Session, conn: GitHubConnection) -> GitHubConnectionOut:
    acts = (
        db.query(GitHubActivity)
        .filter(GitHubActivity.connection_id == conn.id)
        .order_by(GitHubActivity.created_at.desc())
        .limit(30)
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    normalized_url = payload.repo_url.strip()
    if not normalized_url.startswith("http"):
        normalized_url = f"https://github.com/{normalized_url.lstrip('/')}"
    try:
        parse_github_repo_url(normalized_url)
        snapshot = fetch_github_repository_snapshot(normalized_url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    conn = db.query(GitHubConnection).filter(GitHubConnection.project_id == project.id).first()
    now = datetime.now(timezone.utc)
    if conn:
        conn.connected_by = current_user.id
        conn.repo_owner = snapshot["repo_owner"]
        conn.repo_name = snapshot["repo_name"]
        conn.repo_url = snapshot["repo_url"]
        conn.default_branch = snapshot["default_branch"]
        conn.is_private = snapshot["is_private"]
        conn.stars_count = snapshot["stars_count"]
        conn.forks_count = snapshot["forks_count"]
        conn.open_issues_count = snapshot["open_issues_count"]
        conn.repo_metadata = snapshot["repo_metadata"]
        conn.last_synced_at = now
        db.query(GitHubActivity).filter(GitHubActivity.connection_id == conn.id).delete()
    else:
        conn = GitHubConnection(
            project_id=project.id,
            connected_by=current_user.id,
            repo_owner=snapshot["repo_owner"],
            repo_name=snapshot["repo_name"],
            repo_url=snapshot["repo_url"],
            default_branch=snapshot["default_branch"],
            is_private=snapshot["is_private"],
            stars_count=snapshot["stars_count"],
            forks_count=snapshot["forks_count"],
            open_issues_count=snapshot["open_issues_count"],
            repo_metadata=snapshot["repo_metadata"],
            last_synced_at=now,
        )
        db.add(conn)
        db.flush()

    for act in snapshot["activities"]:
        db.add(GitHubActivity(connection_id=conn.id, **act))

    db.commit()
    db.refresh(conn)
    record_audit_log(db, action="GITHUB_REPO_CONNECTED", resource_type="github_connection", user_id=current_user.id, resource_id=str(conn.id))
    return _serialize_github_conn(db, conn)


@github_router.get("", response_model=GitHubConnectionOut | None)
def get_github_connection(
    project_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    conn = db.query(GitHubConnection).filter(GitHubConnection.project_id == project_id).first()
    if not conn:
        return None
    return _serialize_github_conn(db, conn)


@github_router.post("/sync", response_model=GitHubConnectionOut)
def sync_github_repo(
    project_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=True)
    conn = db.query(GitHubConnection).filter(GitHubConnection.project_id == project_id).first()
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No GitHub repository connected to this project")
    try:
        snapshot = fetch_github_repository_snapshot(conn.repo_url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    conn.stars_count = snapshot["stars_count"]
    conn.forks_count = snapshot["forks_count"]
    conn.open_issues_count = snapshot["open_issues_count"]
    conn.default_branch = snapshot["default_branch"]
    conn.repo_metadata = snapshot["repo_metadata"]
    conn.last_synced_at = datetime.now(timezone.utc)
    db.query(GitHubActivity).filter(GitHubActivity.connection_id == conn.id).delete()
    for act in snapshot["activities"]:
        db.add(GitHubActivity(connection_id=conn.id, **act))
    db.commit()
    db.refresh(conn)
    return _serialize_github_conn(db, conn)


@risks_router.post("/analyze", response_model=RiskAssessmentOut)
def run_risk_analysis(
    project_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, project_id, current_user, require_write=False)
    tasks = db.query(Task).filter(Task.project_id == project.id, Task.is_deleted == False).all()
    milestones = db.query(Milestone).filter(Milestone.project_id == project.id).all()
    feedback_list = db.query(Feedback).filter(Feedback.project_id == project.id).all()
    gh_conn = db.query(GitHubConnection).filter(GitHubConnection.project_id == project.id).first()
    sec_latest = (
        db.query(SecurityAssessment)
        .filter(SecurityAssessment.project_id == project.id)
        .order_by(SecurityAssessment.created_at.desc())
        .first()
    )

    res = analyze_project_risks(
        project=project,
        tasks=tasks,
        milestones=milestones,
        feedback_list=feedback_list,
        security_assessment=sec_latest,
        github_connection=gh_conn,
    )
    assessment = RiskAssessment(project_id=project.id, **res)
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


@risks_router.get("", response_model=list[RiskAssessmentOut])
def list_risk_assessments(
    project_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return (
        db.query(RiskAssessment)
        .filter(RiskAssessment.project_id == project_id)
        .order_by(RiskAssessment.created_at.desc())
        .limit(10)
        .all()
    )
