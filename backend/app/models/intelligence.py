import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base, GUID
from app.models.base import UUIDMixin, TimestampMixin, utcnow


class EvidenceSource(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "evidence_sources"

    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)  # github | openalex | arxiv | patents_public
    base_url: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class EvidenceItem(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "evidence_items"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    source_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("evidence_sources.id", ondelete="SET NULL"), nullable=True)
    source_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    publication_date: Mapped[str | None] = mapped_column(String(64), nullable=True)
    repo_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    technologies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    embedding: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ProjectSimilarity(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_similarity"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    max_similarity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    average_similarity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    overlap_level: Mapped[str] = mapped_column(String(32), default="LOW", nullable=False)  # LOW | MODERATE | HIGH | UNKNOWN
    existing_work: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    similar_implementations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    potential_differentiation: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    research_opportunities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    suggested_improvements: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    research_analysis: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    disclaimer: Mapped[str] = mapped_column(Text, nullable=False)


class SecurityAssessment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "security_assessments"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    triggered_by: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    overall_risk_level: Mapped[str] = mapped_column(String(32), default="MEDIUM", nullable=False)
    score: Mapped[float] = mapped_column(Float, default=75.0, nullable=False)
    assets: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    threats: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    controls: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    tools_executed: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    tools_unavailable: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)

    findings: Mapped[list["SecurityFinding"]] = relationship("SecurityFinding", back_populates="assessment", cascade="all, delete-orphan")


class SecurityFinding(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "security_findings"

    assessment_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("security_assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    issue: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="MEDIUM", nullable=False, index=True)  # CRITICAL | HIGH | MEDIUM | LOW | INFO
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    affected_component: Mapped[str] = mapped_column(String(180), nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    remediation_status: Mapped[str] = mapped_column(String(32), default="OPEN", nullable=False)  # OPEN | IN_PROGRESS | REMEDIATED | ACCEPTED
    source_tool: Mapped[str] = mapped_column(String(64), default="ai_architecture_review", nullable=False)

    assessment: Mapped[SecurityAssessment] = relationship("SecurityAssessment", back_populates="findings")


class GitHubConnection(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "github_connections"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    connected_by: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    repo_owner: Mapped[str] = mapped_column(String(120), nullable=False)
    repo_name: Mapped[str] = mapped_column(String(150), nullable=False)
    repo_url: Mapped[str] = mapped_column(String(300), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(80), default="main", nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    stars_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    forks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    open_issues_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    repo_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class GitHubActivity(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "github_activity"

    connection_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("github_connections.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # COMMIT | PULL_REQUEST | ISSUE | BRANCH
    external_id: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    author_login: Mapped[str | None] = mapped_column(String(120), nullable=True)
    url: Mapped[str | None] = mapped_column(String(400), nullable=True)
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    raw_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class RiskAssessment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "risk_assessments"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    overall_risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), default="LOW", nullable=False)
    analysis_method: Mapped[str] = mapped_column(String(64), default="transparent_rule_based_heuristics", nullable=False)
    risk_items: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    metrics_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    recommendations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    disclaimer: Mapped[str] = mapped_column(Text, nullable=False)


class AIMentorMessage(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "ai_mentor_messages"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(24), nullable=False)  # user | assistant
    topic: Mapped[str] = mapped_column(String(64), default="general", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    references: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    generation_mode: Mapped[str] = mapped_column(String(64), default="heuristic", nullable=False)
