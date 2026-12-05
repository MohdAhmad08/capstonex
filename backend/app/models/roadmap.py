import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import GUID, TimestampMixin, UUIDPrimaryKeyMixin


class Roadmap(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "roadmaps"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    total_weeks: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_original_baseline: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    generation_source: Mapped[str] = mapped_column(String(60), default="deterministic_template", nullable=False)

    roadmap_tasks: Mapped[list["RoadmapTask"]] = relationship(
        "RoadmapTask", back_populates="roadmap", cascade="all, delete-orphan"
    )
    milestones: Mapped[list["Milestone"]] = relationship(
        "Milestone", back_populates="roadmap", cascade="all, delete-orphan"
    )


class Milestone(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "milestones"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("roadmaps.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    due_week: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False, index=True)
    approval_status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
    deliverables: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    roadmap: Mapped["Roadmap | None"] = relationship("Roadmap", back_populates="milestones")


class RoadmapTask(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "roadmap_tasks"

    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True
    )
    milestone_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("milestones.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    responsible_role: Mapped[str] = mapped_column(String(80), default="Full-Stack Developer", nullable=False)
    dependencies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    deliverables: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="planned", nullable=False)

    roadmap: Mapped["Roadmap"] = relationship("Roadmap", back_populates="roadmap_tasks")
