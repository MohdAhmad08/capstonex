import uuid
from datetime import datetime, date
from sqlalchemy import String, Integer, Boolean, ForeignKey, Text, JSON, Date, DateTime, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base, GUID
from app.models.base import UUIDMixin, TimestampMixin, SoftDeleteMixin


class Team(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "teams"

    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    invite_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)

    members: Mapped[list["TeamMember"]] = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")
    tasks: Mapped[list["Task"]] = relationship("Task", back_populates="team", cascade="all, delete-orphan")
    milestones: Mapped[list["Milestone"]] = relationship("Milestone", back_populates="team", cascade="all, delete-orphan")


class TeamMember(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "team_members"

    team_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_role: Mapped[str] = mapped_column(String(64), default="MEMBER", nullable=False)  # LEAD | BACKEND | FRONTEND | AI_ML | SECURITY | MEMBER
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", nullable=False)  # INVITED | ACTIVE

    team: Mapped[Team] = relationship("Team", back_populates="members")
    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        UniqueConstraint("team_id", "user_id", name="uq_team_user"),
    )


class Milestone(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "milestones"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("teams.id", ondelete="SET NULL"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="PLANNED", nullable=False, index=True)  # PLANNED | IN_PROGRESS | SUBMITTED | APPROVED | DELAYED | CHANGES_REQUESTED
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approval_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    team: Mapped[Team | None] = relationship("Team", back_populates="milestones")


class Task(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "tasks"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("teams.id", ondelete="SET NULL"), nullable=True, index=True)
    milestone_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("milestones.id", ondelete="SET NULL"), nullable=True, index=True)
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="TODO", nullable=False, index=True)  # TODO | IN_PROGRESS | REVIEW | DONE
    priority: Mapped[str] = mapped_column(String(24), default="MEDIUM", nullable=False)  # LOW | MEDIUM | HIGH | CRITICAL
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    team: Mapped[Team | None] = relationship("Team", back_populates="tasks")
    comments: Mapped[list["TaskComment"]] = relationship("TaskComment", back_populates="task", cascade="all, delete-orphan")


class TaskComment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "task_comments"

    task_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    task: Mapped[Task] = relationship("Task", back_populates="comments")


class MentorAssignment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_assignments"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    mentor_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_by: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    mentor_role: Mapped[str] = mapped_column(String(32), default="MENTOR", nullable=False)  # FACULTY | MENTOR
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", nullable=False)  # PENDING | ACTIVE | DECLINED

    __table_args__ = (
        UniqueConstraint("project_id", "mentor_id", name="uq_project_mentor"),
    )


class Feedback(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "feedback"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    milestone_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("milestones.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(64), default="GENERAL", nullable=False)  # ARCHITECTURE | MILESTONE | CODE | SECURITY | GENERAL
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Notification(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "notifications"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="INFO", nullable=False)  # TASK | MILESTONE | FEEDBACK | RISK | SECURITY | TEAM | SYSTEM
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    link: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class MentorRequest(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_requests"

    project_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    mentor_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="GENERAL", nullable=False)
    priority: Mapped[str] = mapped_column(String(24), default="MEDIUM", nullable=False)  # LOW | MEDIUM | HIGH | URGENT
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="OPEN", nullable=False, index=True)  # OPEN | IN_REVIEW | REPLIED | RESOLVED

    replies: Mapped[list["MentorRequestReply"]] = relationship(
        "MentorRequestReply", back_populates="request", cascade="all, delete-orphan", order_by="MentorRequestReply.created_at.asc()"
    )


class MentorRequestReply(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "mentor_request_replies"

    request_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("mentor_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    request: Mapped[MentorRequest] = relationship("MentorRequest", back_populates="replies")
