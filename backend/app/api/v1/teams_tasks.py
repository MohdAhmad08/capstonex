import secrets
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ensure_project_access, get_current_user
from app.core.websocket import ws_manager
from app.models.project import Project
from app.models.team import Milestone, Task, TaskComment, Team, TeamMember
from app.models.user import User
from app.schemas.team import (
    MilestoneApprovalRequest,
    MilestoneCreate,
    MilestoneOut,
    MilestoneUpdate,
    TaskCommentCreate,
    TaskCommentOut,
    TaskCreate,
    TaskOut,
    TaskUpdate,
    TeamCreate,
    TeamInviteRequest,
    TeamJoinRequest,
    TeamMemberOut,
    TeamMemberUpdate,
    TeamOut,
)
from app.services.audit import create_notification, record_audit_log

teams_router = APIRouter(prefix="/teams", tags=["Teams"])
tasks_router = APIRouter(prefix="/tasks", tags=["Kanban Tasks"])
milestones_router = APIRouter(prefix="/milestones", tags=["Milestones"])


def _serialize_team(db: Session, team: Team) -> TeamOut:
    members_out: list[TeamMemberOut] = []
    for tm in team.members:
        u = db.query(User).filter(User.id == tm.user_id).first()
        if u:
            members_out.append(
                TeamMemberOut(
                    id=tm.id,
                    user_id=tm.user_id,
                    full_name=u.full_name,
                    email=u.email,
                    team_role=tm.team_role,
                    status=tm.status,
                )
            )
    return TeamOut(
        id=team.id,
        name=team.name,
        description=team.description,
        owner_id=team.owner_id,
        invite_code=team.invite_code,
        members=members_out,
        created_at=team.created_at,
    )


def _serialize_task(db: Session, task: Task) -> TaskOut:
    assignee_name = None
    if task.assignee_id:
        u = db.query(User).filter(User.id == task.assignee_id).first()
        assignee_name = u.full_name if u else None
    comments_out: list[TaskCommentOut] = []
    for c in task.comments:
        author = db.query(User).filter(User.id == c.author_id).first()
        comments_out.append(
            TaskCommentOut(
                id=c.id,
                task_id=c.task_id,
                author_id=c.author_id,
                author_name=author.full_name if author else "Member",
                content=c.content,
                created_at=c.created_at,
            )
        )
    return TaskOut(
        id=task.id,
        project_id=task.project_id,
        team_id=task.team_id,
        milestone_id=task.milestone_id,
        assignee_id=task.assignee_id,
        assignee_name=assignee_name,
        created_by=task.created_by,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_date=task.due_date,
        position=task.position,
        tags=task.tags,
        comments=comments_out,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@teams_router.get("", response_model=list[TeamOut])
def list_my_teams(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role == "ADMIN":
        teams = db.query(Team).filter(Team.is_deleted == False).order_by(Team.created_at.desc()).all()
    else:
        member_team_ids = [
            m.team_id
            for m in db.query(TeamMember).filter(TeamMember.user_id == current_user.id, TeamMember.status == "ACTIVE").all()
        ]
        teams = (
            db.query(Team)
            .filter(Team.is_deleted == False, (Team.owner_id == current_user.id) | (Team.id.in_(member_team_ids)))
            .order_by(Team.created_at.desc())
            .all()
        )
    return [_serialize_team(db, t) for t in teams]


@teams_router.post("", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
def create_team(payload: TeamCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    invite_code = f"CX-{secrets.token_hex(3).upper()}"
    team = Team(
        name=payload.name.strip(),
        description=payload.description,
        owner_id=current_user.id,
        invite_code=invite_code,
    )
    db.add(team)
    db.flush()
    db.add(TeamMember(team_id=team.id, user_id=current_user.id, team_role="LEAD", status="ACTIVE"))

    if payload.project_id:
        proj = ensure_project_access(db, payload.project_id, current_user, require_write=True)
        proj.team_id = team.id

    db.commit()
    db.refresh(team)
    record_audit_log(db, action="TEAM_CREATED", resource_type="team", user_id=current_user.id, resource_id=str(team.id))
    return _serialize_team(db, team)


@teams_router.post("/{team_id}/invite", response_model=TeamOut)
def invite_member(
    team_id: uuid.UUID,
    payload: TeamInviteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    team = db.query(Team).filter(Team.id == team_id, Team.is_deleted == False).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if team.owner_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the team owner can invite members")

    user = db.query(User).filter(User.email == payload.email.lower().strip(), User.is_deleted == False).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No registered user found with that email")

    existing = db.query(TeamMember).filter(TeamMember.team_id == team.id, TeamMember.user_id == user.id).first()
    if existing:
        existing.team_role = payload.team_role.upper()
        existing.status = "ACTIVE"
    else:
        db.add(TeamMember(team_id=team.id, user_id=user.id, team_role=payload.team_role.upper(), status="ACTIVE"))
    db.commit()

    create_notification(
        db,
        user_id=user.id,
        title=f"Added to team: {team.name}",
        message=f"{current_user.full_name} added you to '{team.name}' as {payload.team_role.upper()}.",
        category="TEAM",
        link="/team",
    )
    db.refresh(team)
    return _serialize_team(db, team)


@teams_router.post("/join", response_model=TeamOut)
def join_team_by_code(
    payload: TeamJoinRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    team = db.query(Team).filter(Team.invite_code == payload.invite_code.strip().upper(), Team.is_deleted == False).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid team invite code")

    existing = db.query(TeamMember).filter(TeamMember.team_id == team.id, TeamMember.user_id == current_user.id).first()
    if not existing:
        db.add(TeamMember(team_id=team.id, user_id=current_user.id, team_role=payload.team_role.upper(), status="ACTIVE"))
        db.commit()
    db.refresh(team)
    return _serialize_team(db, team)


@teams_router.patch("/{team_id}/members/{member_id}", response_model=TeamOut)
def update_member_role(
    team_id: uuid.UUID,
    member_id: uuid.UUID,
    payload: TeamMemberUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    team = db.query(Team).filter(Team.id == team_id, Team.is_deleted == False).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if team.owner_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team owner can update member roles")

    tm = db.query(TeamMember).filter(TeamMember.id == member_id, TeamMember.team_id == team_id).first()
    if not tm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team member not found")
    tm.team_role = payload.team_role.upper()
    db.commit()
    db.refresh(team)
    return _serialize_team(db, team)


@tasks_router.get("", response_model=list[TaskOut])
def list_tasks(
    project_id: uuid.UUID = Query(...),
    status_filter: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    query = db.query(Task).filter(Task.project_id == project_id, Task.is_deleted == False)
    if status_filter:
        query = query.filter(Task.status == status_filter.upper())
    tasks = query.order_by(Task.position.asc(), Task.created_at.asc()).all()
    return [_serialize_task(db, t) for t in tasks]


@tasks_router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    valid_statuses = {"TODO", "IN_PROGRESS", "REVIEW", "DONE"}
    st = payload.status.upper()
    if st not in valid_statuses:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid task status")

    task = Task(
        project_id=project.id,
        team_id=payload.team_id or project.team_id,
        milestone_id=payload.milestone_id,
        assignee_id=payload.assignee_id,
        created_by=current_user.id,
        title=payload.title.strip(),
        description=payload.description,
        status=st,
        priority=payload.priority.upper(),
        due_date=payload.due_date,
        tags=payload.tags,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    if task.assignee_id and task.assignee_id != current_user.id:
        create_notification(
            db,
            user_id=task.assignee_id,
            title="New Task Assigned",
            message=f"You were assigned '{task.title}' ({task.priority}).",
            category="TASK",
            link="/kanban",
        )

    background_tasks.add_task(
        ws_manager.broadcast_to_project,
        str(project.id),
        "task_created",
        {"task_id": str(task.id), "title": task.title, "status": task.status},
    )
    return _serialize_task(db, task)


@tasks_router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id, Task.is_deleted == False).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    ensure_project_access(db, task.project_id, current_user, require_write=True)

    updates = payload.model_dump(exclude_unset=True)
    if "status" in updates and updates["status"]:
        st = updates["status"].upper()
        if st not in {"TODO", "IN_PROGRESS", "REVIEW", "DONE"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Kanban status")
        updates["status"] = st
    if "priority" in updates and updates["priority"]:
        updates["priority"] = updates["priority"].upper()

    for k, v in updates.items():
        setattr(task, k, v)
    db.commit()
    db.refresh(task)

    background_tasks.add_task(
        ws_manager.broadcast_to_project,
        str(task.project_id),
        "task_updated",
        {"task_id": str(task.id), "title": task.title, "status": task.status},
    )
    return _serialize_task(db, task)


@tasks_router.delete("/{task_id}")
def delete_task(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id, Task.is_deleted == False).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    ensure_project_access(db, task.project_id, current_user, require_write=True)
    task.is_deleted = True
    task.deleted_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Task deleted"}


@tasks_router.post("/{task_id}/comments", response_model=TaskCommentOut, status_code=status.HTTP_201_CREATED)
def add_task_comment(
    task_id: uuid.UUID,
    payload: TaskCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id, Task.is_deleted == False).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    ensure_project_access(db, task.project_id, current_user, require_write=False)
    comment = TaskComment(task_id=task.id, author_id=current_user.id, content=payload.content.strip())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return TaskCommentOut(
        id=comment.id,
        task_id=comment.task_id,
        author_id=comment.author_id,
        author_name=current_user.full_name,
        content=comment.content,
        created_at=comment.created_at,
    )


@milestones_router.get("", response_model=list[MilestoneOut])
def list_milestones(
    project_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return (
        db.query(Milestone)
        .filter(Milestone.project_id == project_id)
        .order_by(Milestone.order_index.asc(), Milestone.created_at.asc())
        .all()
    )


@milestones_router.post("", response_model=MilestoneOut, status_code=status.HTTP_201_CREATED)
def create_milestone(
    payload: MilestoneCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    ms = Milestone(
        project_id=project.id,
        team_id=payload.team_id or project.team_id,
        title=payload.title.strip(),
        description=payload.description,
        due_date=payload.due_date,
        order_index=payload.order_index,
        status="PLANNED",
    )
    db.add(ms)
    db.commit()
    db.refresh(ms)
    return ms


@milestones_router.patch("/{milestone_id}", response_model=MilestoneOut)
def update_milestone(
    milestone_id: uuid.UUID,
    payload: MilestoneUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ms = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not ms:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    ensure_project_access(db, ms.project_id, current_user, require_write=True)

    for k, v in payload.model_dump(exclude_unset=True).items():
        if k == "status" and v:
            v = v.upper()
        setattr(ms, k, v)
    db.commit()
    db.refresh(ms)
    background_tasks.add_task(
        ws_manager.broadcast_to_project,
        str(ms.project_id),
        "milestone_updated",
        {"milestone_id": str(ms.id), "title": ms.title, "status": ms.status},
    )
    return ms


@milestones_router.post("/{milestone_id}/approve", response_model=MilestoneOut)
def approve_or_reject_milestone(
    milestone_id: uuid.UUID,
    payload: MilestoneApprovalRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in ("FACULTY", "MENTOR", "ADMIN"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Faculty, Mentor, or Admin can approve milestones")
    ms = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not ms:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    project = ensure_project_access(db, ms.project_id, current_user, require_write=False)

    ms.status = payload.decision
    ms.approved_by = current_user.id
    ms.approved_at = datetime.now(timezone.utc)
    ms.approval_notes = payload.notes
    db.commit()
    db.refresh(ms)

    create_notification(
        db,
        user_id=project.owner_id,
        title=f"Milestone {payload.decision.title()}: {ms.title}",
        message=f"{current_user.full_name} marked milestone '{ms.title}' as {payload.decision}.",
        category="MILESTONE",
        link="/faculty",
    )
    background_tasks.add_task(
        ws_manager.broadcast_to_project,
        str(ms.project_id),
        "milestone_approved",
        {"milestone_id": str(ms.id), "status": ms.status},
    )
    record_audit_log(db, action="MILESTONE_REVIEWED", resource_type="milestone", user_id=current_user.id, resource_id=str(ms.id), details={"decision": payload.decision})
    return ms
