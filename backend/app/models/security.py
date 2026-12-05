import uuid
from sqlalchemy import Boolean, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import GUID, TimestampMixin, UUIDPrimaryKeyMixin


class SecurityAssessment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "security_assessments"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id"), nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    overall_rating: Mapped[str] = mapped_column(String(30), default="MODERATE", nullable=False)
    assets: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    threats: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    controls: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    recommendations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    executed_scanners: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    scanner_statuses: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)

    findings: Mapped[list["SecurityFinding"]] = relationship(
        "SecurityFinding", back_populates="assessment", cascade="all, delete-orphan"
    )


class SecurityFinding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "security_findings"

    assessment_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("security_assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    issue: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    affected_component: Mapped[str] = mapped_column(String(150), nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    remediation_status: Mapped[str] = mapped_column(String(30), default="open", nullable=False)
    source_tool: Mapped[str] = mapped_column(String(60), default="rule_threat_model", nullable=False)
    is_scanner_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    assessment: Mapped["SecurityAssessment"] = relationship("SecurityAssessment", back_populates="findings")
