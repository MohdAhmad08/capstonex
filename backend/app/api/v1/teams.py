import secrets
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ensure_project_access, get_current_user
from app.core.websocket import ws_manager
from app.models.project import Project
from app.models.team import Milestone, Notification, Task, TaskComment, Team, TeamMember
from app.models.user import User
from app.schemas.team import (
    MilestoneApprovalRequest,
    MilestoneCreate,
    MilestoneOut,
    MilestoneUpdate,
    NotificationOut,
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
tasks_router = APIRouter(prefix="/tasks", tags=["Tasks & Kanban"])
milestones_router = APIRouter(prefix="/milestones", tags=["Milestones"])
notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _serialize_team(team: Team) -> TeamOut:
    members_out = [
        TeamMemberOut(
            id=m.id,
            user_id=m.user_id,
            full_name=m.user.full_name if m.user else "Member",
            email=m.user.email if m.user else "",
            team_role=m.team_role,
            status=m.status,
        )
        for m in team.members
    ]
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
    comments_out = []
    for c in task.comments:
        au = db.query(User).filter(User.id == c.author_id).first()
        comments_out.append(
            TaskCommentOut(
                id=c.id,
                task_id=c.task_id,
                author_id=c.author_id,
                author_name=au.full_name if au else "User",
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
def list_my_teams(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role == "ADMIN":
        teams = db.query(Team).filter(Team.is_deleted == False).order_by(Team.created_at.desc()).all()
    else:
        member_team_ids = [
            tm.team_id
            for tm in db.query(TeamMember).filter(TeamMember.user_id == current_user.id).all()
        ]
        teams = (
            db.query(Team)
            .filter(Team.is_deleted == False, (Team.owner_id == current_user.id) | (Team.id.in_(member_team_ids)))
            .order_by(Team.created_at.desc())
            .all()
        )
    return [_serialize_team(t) for t in teams]


@teams_router.post("", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
def create_team(payload: TeamCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    invite_code = secrets.token_hex(4).upper()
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
    return _serialize_team(team)


@teams_router.post("/join", response_model=TeamOut)
def join_team_by_code(payload: TeamJoinRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.invite_code == payload.invite_code.strip().upper(), Team.is_deleted == False).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid team invite code")

    existing = db.query(TeamMember).filter(TeamMember.team_id == team.id, TeamMember.user_id == current_user.id).first()
    if existing:
        existing.status = "ACTIVE"
        existing.team_role = payload.team_role
    else:
        db.add(TeamMember(team_id=team.id, user_id=current_user.id, team_role=payload.team_role, status="ACTIVE"))
    db.commit()
    db.refresh(team)
    create_notification(
        db,
        user_id=team.owner_id,
        title="New Team Member Joined",
        message=f"{current_user.full_name} joined team '{team.name}'.",
        category="TEAM",
        link="/team",
    )
    return _serialize_team(team)


@teams_router.post("/{team_id}/invite", response_model=TeamOut)
def invite_team_member(
    team_id: uuid.UUID,
    payload: TeamInviteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.query(Team).filter(Team.id == team_id, Team.is_deleted == False).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if team.owner_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team owner can invite members")

    invitee = db.query(User).filter(User.email == payload.email.lower().strip(), User.is_deleted == False).first()
    if not invitee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No registered user found with that email")

    existing = db.query(TeamMember).filter(TeamMember.team_id == team.id, TeamMember.user_id == invitee.id).first()
    if existing:
        existing.team_role = payload.team_role
        existing.status = "ACTIVE"
    else:
        db.add(TeamMember(team_id=team.id, user_id=invitee.id, team_role=payload.team_role, status="ACTIVE"))
    db.commit()
    db.refresh(team)
    create_notification(
        db,
        user_id=invitee.id,
        title="Added to Capstone Team",
        message=f"You were added to team '{team.name}' as {payload.team_role}.",
        category="TEAM",
        link="/team",
    )
    return _serialize_team(team)


@teams_router.patch("/{team_id}/members/{member_id}", response_model=TeamOut)
def update_team_member_role(
    team_id: uuid.UUID,
    member_id: uuid.UUID,
    payload: TeamMemberUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.query(Team).filter(Team.id == team_id, Team.is_deleted == False).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if team.owner_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team owner can update member roles")

    member = db.query(TeamMember).filter(TeamMember.id == member_id, TeamMember.team_id == team_id).first()
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team member not found")
    member.team_role = payload.team_role
    db.commit()
    db.refresh(team)
    return _serialize_team(team)


@tasks_router.get("", response_model=list[TaskOut])
def list_tasks(
    project_id: uuid.UUID = Query(...),
    status_filter: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    q = db.query(Task).filter(Task.project_id == project_id, Task.is_deleted == False)
    if status_filter:
        q = q.filter(Task.status == status_filter.upper())
    tasks = q.order_by(Task.position.asc(), Task.created_at.asc()).all()
    return [_serialize_task(db, t) for t in tasks]


@tasks_router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    max_pos = db.query(Task).filter(Task.project_id == project.id).count()
    task = Task(
        project_id=project.id,
        team_id=payload.team_id or project.team_id,
        milestone_id=payload.milestone_id,
        assignee_id=payload.assignee_id,
        created_by=current_user.id,
        title=payload.title.strip(),
        description=payload.description,
        status=payload.status.upper(),
        priority=payload.priority.upper(),
        due_date=payload.due_date,
        position=max_pos,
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
            message=f"'{task.title}' was assigned to you.",
            category="TASK",
            link="/kanban",
        )

    await ws_manager.broadcast_to_project(
        str(project.id),
        "TASK_CREATED",
        {"task_id": str(task.id), "title": task.title, "status": task.status},
    )
    return _serialize_task(db, task)


@tasks_router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(Task).filter(Task.id == task_id, Task.is_deleted == False).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    ensure_project_access(db, task.project_id, current_user, require_write=True)

    updates = payload.model_dump(exclude_unset=True)
    if "status" in updates and updates["status"]:
        updates["status"] = updates["status"].upper()
    if "priority" in updates and updates["priority"]:
        updates["priority"] = updates["priority"].upper()
    for k, v in updates.items():
        setattr(task, k, v)
    db.commit()
    db.refresh(task)

    await ws_manager.broadcast_to_project(
        str(task.project_id),
        "TASK_UPDATED",
        {"task_id": str(task.id), "title": task.title, "status": task.status},
    )
    return _serialize_task(db, task)


@tasks_router.delete("/{task_id}")
def delete_task(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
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
async def add_task_comment(
    task_id: uuid.UUID,
    payload: TaskCommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(Task).filter(Task.id == task_id, Task.is_deleted == False).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    ensure_project_access(db, task.project_id, current_user, require_write=False)
    comment = TaskComment(task_id=task.id, author_id=current_user.id, content=payload.content.strip())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    await ws_manager.broadcast_to_project(
        str(task.project_id),
        "TASK_COMMENTED",
        {"task_id": str(task.id), "author": current_user.full_name},
    )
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    m = Milestone(
        project_id=project.id,
        team_id=payload.team_id or project.team_id,
        title=payload.title.strip(),
        description=payload.description,
        due_date=payload.due_date,
        order_index=payload.order_index,
        status="PLANNED",
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@milestones_router.patch("/{milestone_id}", response_model=MilestoneOut)
async def update_milestone(
    milestone_id: uuid.UUID,
    payload: MilestoneUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    ensure_project_access(db, m.project_id, current_user, require_write=True)
    for k, v in payload.model_dump(exclude_unset=True).items():
        if k == "status" and v:
            v = v.upper()
        setattr(m, k, v)
    db.commit()
    db.refresh(m)
    await ws_manager.broadcast_to_project(
        str(m.project_id),
        "MILESTONE_UPDATED",
        {"milestone_id": str(m.id), "title": m.title, "status": m.status},
    )
    return m


@milestones_router.post("/{milestone_id}/submit", response_model=MilestoneOut)
async def submit_milestone_for_review(
    milestone_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    ensure_project_access(db, m.project_id, current_user, require_write=True)
    m.status = "SUBMITTED"
    db.commit()
    db.refresh(m)
    await ws_manager.broadcast_to_project(
        str(m.project_id),
        "MILESTONE_SUBMITTED",
        {"milestone_id": str(m.id), "title": m.title},
    )
    return m


@milestones_router.post("/{milestone_id}/review", response_model=MilestoneOut)
async def review_milestone(
    milestone_id: uuid.UUID,
    payload: MilestoneApprovalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role not in ("FACULTY", "MENTOR", "ADMIN"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Faculty, Mentor, or Admin can approve milestones")
    m = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    project = ensure_project_access(db, m.project_id, current_user, require_write=False)

    m.status = payload.decision
    m.approved_by = current_user.id
    m.approved_at = datetime.now(timezone.utc)
    m.approval_notes = payload.notes
    db.commit()
    db.refresh(m)

    create_notification(
        db,
        user_id=project.owner_id,
        title=f"Milestone {payload.decision}",
        message=f"'{m.title}' was marked {payload.decision} by {current_user.full_name}.",
        category="MILESTONE",
        link="/roadmap",
    )
    await ws_manager.broadcast_to_project(
        str(m.project_id),
        "MILESTONE_REVIEWED",
        {"milestone_id": str(m.id), "status": m.status, "reviewer": current_user.full_name},
    )
    return m


@notifications_router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        q = q.filter(Notification.is_read == False)
    return q.order_by(Notification.created_at.desc()).limit(50).all()


@notifications_router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    n.is_read = True
    db.commit()
    db.refresh(n)
    return n


@notifications_router.post("/read-all")
def mark_all_notifications_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == False).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked read"}
