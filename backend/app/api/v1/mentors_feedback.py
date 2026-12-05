import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ensure_project_access, get_current_user, require_roles
from app.core.websocket import ws_manager
from app.models.project import Project
from app.models.team import Feedback, MentorAssignment, MentorRequest, MentorRequestReply, Notification, TeamMember
from app.models.user import User
from app.schemas.project import ProjectOut
from app.schemas.team import (
    FeedbackCreate,
    FeedbackOut,
    MentorInviteRequest,
    MentorRequestCreate,
    MentorRequestOut,
    MentorRequestReplyCreate,
    MentorRequestReplyOut,
    MentorRequestStatusUpdate,
    NotificationOut,
)
from app.services.audit import create_notification, record_audit_log

mentors_router = APIRouter(prefix="/mentors", tags=["Faculty & Mentors"])
feedback_router = APIRouter(prefix="/feedback", tags=["Feedback"])
notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])


@mentors_router.post("/invite")
def invite_mentor_to_project(
    payload: MentorInviteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=True)
    mentor_user = db.query(User).filter(User.email == payload.mentor_email.lower().strip(), User.is_deleted == False).first()
    if not mentor_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No registered mentor/faculty user with that email")
    if mentor_user.role not in ("FACULTY", "MENTOR", "ADMIN"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target user does not hold FACULTY or MENTOR role")

    existing = (
        db.query(MentorAssignment)
        .filter(MentorAssignment.project_id == project.id, MentorAssignment.mentor_id == mentor_user.id)
        .first()
    )
    if existing:
        existing.status = "ACTIVE"
        existing.mentor_role = payload.mentor_role
    else:
        db.add(
            MentorAssignment(
                project_id=project.id,
                mentor_id=mentor_user.id,
                assigned_by=current_user.id,
                mentor_role=payload.mentor_role,
                status="ACTIVE",
            )
        )
    db.commit()

    create_notification(
        db,
        user_id=mentor_user.id,
        title=f"Assigned to Capstone: {project.title}",
        message=f"{current_user.full_name} invited you as {payload.mentor_role} on '{project.title}'.",
        category="TEAM",
        link="/faculty",
    )
    record_audit_log(db, action="MENTOR_ASSIGNED", resource_type="project", user_id=current_user.id, resource_id=str(project.id), details={"mentor_id": str(mentor_user.id)})
    return {"message": f"Assigned {mentor_user.full_name} as {payload.mentor_role}"}


@mentors_router.get("/assigned-projects", response_model=list[ProjectOut])
def get_assigned_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("FACULTY", "MENTOR", "ADMIN")),
):
    if current_user.role == "ADMIN":
        return db.query(Project).filter(Project.is_deleted == False).order_by(Project.updated_at.desc()).all()
    assigned_ids = [
        a.project_id
        for a in db.query(MentorAssignment)
        .filter(MentorAssignment.mentor_id == current_user.id, MentorAssignment.status == "ACTIVE")
        .all()
    ]
    return db.query(Project).filter(Project.id.in_(assigned_ids), Project.is_deleted == False).all()


@mentors_router.get("/project/{project_id}")
def list_project_mentors(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    rows = db.query(MentorAssignment).filter(MentorAssignment.project_id == project_id).all()
    result = []
    for r in rows:
        u = db.query(User).filter(User.id == r.mentor_id).first()
        if u:
            result.append(
                {
                    "assignment_id": str(r.id),
                    "mentor_id": str(u.id),
                    "full_name": u.full_name,
                    "email": u.email,
                    "mentor_role": r.mentor_role,
                    "status": r.status,
                }
            )
    return result


def _serialize_mentor_request(db: Session, req: MentorRequest) -> MentorRequestOut:
    student = db.query(User).filter(User.id == req.student_id).first()
    mentor = db.query(User).filter(User.id == req.mentor_id).first() if req.mentor_id else None
    project = db.query(Project).filter(Project.id == req.project_id).first() if req.project_id else None
    replies_out: list[MentorRequestReplyOut] = []
    for rep in req.replies:
        author = db.query(User).filter(User.id == rep.author_id).first()
        replies_out.append(
            MentorRequestReplyOut(
                id=rep.id,
                request_id=rep.request_id,
                author_id=rep.author_id,
                author_name=author.full_name if author else "User",
                author_role=author.role if author else "MEMBER",
                content=rep.content,
                created_at=rep.created_at,
            )
        )
    return MentorRequestOut(
        id=req.id,
        project_id=req.project_id,
        project_title=project.title if project else None,
        student_id=req.student_id,
        student_name=student.full_name if student else "Student",
        student_email=student.email if student else "",
        mentor_id=req.mentor_id,
        mentor_name=mentor.full_name if mentor else None,
        mentor_email=mentor.email if mentor else None,
        subject=req.subject,
        category=req.category,
        priority=req.priority,
        description=req.description,
        status=req.status,
        replies=replies_out,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


def _can_access_mentor_request(db: Session, req: MentorRequest, user: User) -> bool:
    if user.role == "ADMIN":
        return True
    if req.student_id == user.id:
        return True
    if req.mentor_id == user.id:
        return True
    if user.role in ("FACULTY", "MENTOR"):
        if req.mentor_id is None:
            return True
        if req.project_id:
            assigned = (
                db.query(MentorAssignment)
                .filter(
                    MentorAssignment.project_id == req.project_id,
                    MentorAssignment.mentor_id == user.id,
                    MentorAssignment.status == "ACTIVE",
                )
                .first()
            )
            if assigned:
                return True
    if req.project_id:
        proj = db.query(Project).filter(Project.id == req.project_id, Project.is_deleted == False).first()
        if proj and proj.owner_id == user.id:
            return True
        if proj and proj.team_id:
            tm = (
                db.query(TeamMember)
                .filter(TeamMember.team_id == proj.team_id, TeamMember.user_id == user.id, TeamMember.status == "ACTIVE")
                .first()
            )
            if tm:
                return True
    return False


@mentors_router.get("/requests", response_model=list[MentorRequestOut])
def list_mentor_requests(
    status_filter: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(MentorRequest)
    if current_user.role == "ADMIN":
        pass
    elif current_user.role in ("FACULTY", "MENTOR"):
        assigned_proj_ids = [
            a.project_id
            for a in db.query(MentorAssignment)
            .filter(MentorAssignment.mentor_id == current_user.id, MentorAssignment.status == "ACTIVE")
            .all()
        ]
        query = query.filter(
            (MentorRequest.mentor_id == current_user.id)
            | (MentorRequest.mentor_id.is_(None))
            | (MentorRequest.project_id.in_(assigned_proj_ids))
        )
    else:
        team_ids = [
            tm.team_id
            for tm in db.query(TeamMember).filter(TeamMember.user_id == current_user.id, TeamMember.status == "ACTIVE").all()
        ]
        proj_ids = [
            p.id
            for p in db.query(Project)
            .filter(Project.is_deleted == False, (Project.owner_id == current_user.id) | (Project.team_id.in_(team_ids)))
            .all()
        ]
        query = query.filter((MentorRequest.student_id == current_user.id) | (MentorRequest.project_id.in_(proj_ids)))

    if status_filter:
        query = query.filter(MentorRequest.status == status_filter.upper())

    rows = query.order_by(MentorRequest.updated_at.desc()).all()
    return [_serialize_mentor_request(db, r) for r in rows]


@mentors_router.post("/requests", response_model=MentorRequestOut, status_code=status.HTTP_201_CREATED)
def create_mentor_request(
    payload: MentorRequestCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.project_id:
        ensure_project_access(db, payload.project_id, current_user, require_write=False)

    target_mentor: User | None = None
    if payload.mentor_id:
        target_mentor = (
            db.query(User)
            .filter(User.id == payload.mentor_id, User.is_deleted == False, User.is_active == True)
            .first()
        )
        if not target_mentor or target_mentor.role not in ("FACULTY", "MENTOR", "ADMIN"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected recipient must be an active Faculty or Mentor")

    req = MentorRequest(
        project_id=payload.project_id,
        student_id=current_user.id,
        mentor_id=target_mentor.id if target_mentor else None,
        subject=payload.subject.strip(),
        category=payload.category.upper(),
        priority=payload.priority.upper(),
        description=payload.description.strip(),
        status="OPEN",
    )
    db.add(req)
    db.commit()
    db.refresh(req)

    notified_ids: set[uuid.UUID] = set()
    if target_mentor:
        notified_ids.add(target_mentor.id)
    elif payload.project_id:
        for ma in db.query(MentorAssignment).filter(MentorAssignment.project_id == payload.project_id, MentorAssignment.status == "ACTIVE").all():
            notified_ids.add(ma.mentor_id)
    else:
        for m in db.query(User).filter(User.role.in_(["FACULTY", "MENTOR"]), User.is_active == True, User.is_deleted == False).limit(10).all():
            notified_ids.add(m.id)

    for uid in notified_ids:
        if uid != current_user.id:
            create_notification(
                db,
                user_id=uid,
                title=f"Mentor Request [{req.priority}]: {req.subject}",
                message=f"{current_user.full_name} sent a help request: {req.description[:120]}",
                category="FEEDBACK",
                link="/faculty",
            )

    if req.project_id:
        background_tasks.add_task(
            ws_manager.broadcast_to_project,
            str(req.project_id),
            "mentor_request_created",
            {"request_id": str(req.id), "subject": req.subject},
        )
    record_audit_log(db, action="MENTOR_REQUEST_CREATED", resource_type="mentor_request", user_id=current_user.id, resource_id=str(req.id))
    return _serialize_mentor_request(db, req)


@mentors_router.post("/requests/{request_id}/replies", response_model=MentorRequestOut)
def reply_to_mentor_request(
    request_id: uuid.UUID,
    payload: MentorRequestReplyCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(MentorRequest).filter(MentorRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mentor request not found")
    if not _can_access_mentor_request(db, req, current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have access to this mentor request")

    reply = MentorRequestReply(
        request_id=req.id,
        author_id=current_user.id,
        content=payload.content.strip(),
    )
    db.add(reply)

    if current_user.role in ("FACULTY", "MENTOR", "ADMIN"):
        if req.mentor_id is None:
            req.mentor_id = current_user.id
        if req.status != "RESOLVED":
            req.status = "REPLIED"
        if req.student_id != current_user.id:
            create_notification(
                db,
                user_id=req.student_id,
                title=f"Mentor Replied: {req.subject}",
                message=f"{current_user.full_name}: {reply.content[:120]}",
                category="FEEDBACK",
                link="/mentor-lab",
            )
    else:
        if req.status == "REPLIED":
            req.status = "OPEN"
        if req.mentor_id and req.mentor_id != current_user.id:
            create_notification(
                db,
                user_id=req.mentor_id,
                title=f"Student Follow-up: {req.subject}",
                message=f"{current_user.full_name}: {reply.content[:120]}",
                category="FEEDBACK",
                link="/faculty",
            )

    db.commit()
    db.refresh(req)

    if req.project_id:
        background_tasks.add_task(
            ws_manager.broadcast_to_project,
            str(req.project_id),
            "mentor_request_replied",
            {"request_id": str(req.id), "status": req.status},
        )
    record_audit_log(db, action="MENTOR_REQUEST_REPLIED", resource_type="mentor_request", user_id=current_user.id, resource_id=str(req.id))
    return _serialize_mentor_request(db, req)


@mentors_router.patch("/requests/{request_id}/status", response_model=MentorRequestOut)
def update_mentor_request_status(
    request_id: uuid.UUID,
    payload: MentorRequestStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(MentorRequest).filter(MentorRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mentor request not found")
    if not _can_access_mentor_request(db, req, current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have access to this mentor request")
    req.status = payload.status
    db.commit()
    db.refresh(req)
    return _serialize_mentor_request(db, req)


@feedback_router.get("", response_model=list[FeedbackOut])
def list_feedback(
    project_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    items = db.query(Feedback).filter(Feedback.project_id == project_id).order_by(Feedback.created_at.desc()).all()
    out: list[FeedbackOut] = []
    for f in items:
        author = db.query(User).filter(User.id == f.author_id).first()
        out.append(
            FeedbackOut(
                id=f.id,
                project_id=f.project_id,
                author_id=f.author_id,
                author_name=author.full_name if author else "Reviewer",
                author_role=author.role if author else None,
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
def submit_feedback(
    payload: FeedbackCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=False)
    fb = Feedback(
        project_id=project.id,
        author_id=current_user.id,
        milestone_id=payload.milestone_id,
        category=payload.category.upper(),
        rating=payload.rating,
        content=payload.content.strip(),
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)

    if project.owner_id != current_user.id:
        create_notification(
            db,
            user_id=project.owner_id,
            title=f"New {fb.category} Feedback on {project.title}",
            message=f"{current_user.full_name} posted feedback: {fb.content[:120]}",
            category="FEEDBACK",
            link=f"/projects/{project.id}",
        )

    background_tasks.add_task(
        ws_manager.broadcast_to_project,
        str(project.id),
        "feedback_added",
        {"feedback_id": str(fb.id), "author": current_user.full_name, "category": fb.category},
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


@feedback_router.patch("/{feedback_id}/resolve")
def resolve_feedback(
    feedback_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback not found")
    ensure_project_access(db, fb.project_id, current_user, require_write=True)
    fb.is_resolved = True
    db.commit()
    return {"message": "Feedback marked as resolved"}


@notifications_router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        query = query.filter(Notification.is_read == False)
    return query.order_by(Notification.created_at.desc()).limit(50).all()


@notifications_router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notif = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"message": "Notification marked read"}


@notifications_router.post("/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == False).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked read"}
