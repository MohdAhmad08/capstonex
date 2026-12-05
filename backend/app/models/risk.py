import uuid
from sqlalchemy import Boolean, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.base import GUID, TimestampMixin, UUIDPrimaryKeyMixin


class RiskAssessment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "risk_assessments"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    overall_risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(30), default="LOW", nullable=False)
    methodology: Mapped[str] = mapped_column(
        String(80), default="transparent_rule_based_telemetry", nullable=False
    )
    signals: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    schedule_risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    technical_risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    resource_risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    team_risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    integration_risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    recommended_actions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)


class RoadmapAdaptation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "roadmap_adaptations"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    original_roadmap_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False
    )
    recommended_roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("roadmaps.id", ondelete="SET NULL"), nullable=True
    )
    delayed_milestones: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    affected_dependencies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    proposed_changes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    approval_status: Mapped[str] = mapped_column(String(30), default="pending_approval", nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
