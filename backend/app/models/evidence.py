import uuid
from datetime import datetime
from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import GUID, TimestampMixin, UUIDPrimaryKeyMixin, utcnow


class EvidenceSource(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "evidence_sources"

    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False)
    base_url: Mapped[str] = mapped_column(String(255), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(default=True, nullable=False)


class EvidenceItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "evidence_items"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("evidence_sources.id", ondelete="SET NULL"), nullable=True
    )
    source_name: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    publication_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    repository_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    technologies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    embedding: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ProjectSimilarity(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "project_similarity"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    overall_similarity_index: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    existing_work_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    similar_implementations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    potential_differentiation: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    research_opportunities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    suggested_improvements: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    connector_statuses: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    limitations_notice: Mapped[str] = mapped_column(
        Text,
        default="Similarity reflects retrieved public metadata only; it does not guarantee novelty or legal patentability.",
        nullable=False,
    )


class ResearchAnalysis(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "research_analyses"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    extracted_papers: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    related_work_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    candidate_research_gaps: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    potential_research_questions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    possible_contributions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    research_extension_ideas: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source_grounding_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
