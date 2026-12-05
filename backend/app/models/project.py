import uuid
from datetime import date
from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Text, JSON, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base, GUID
from app.models.base import UUIDMixin, TimestampMixin, SoftDeleteMixin


class Project(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "projects"

    owner_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("teams.id", ondelete="SET NULL"), nullable=True, index=True)

    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_solution: Mapped[str] = mapped_column(Text, nullable=False)
    target_users: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    required_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    technology_stack: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Intermediate", nullable=False)
    estimated_duration_weeks: Mapped[int] = mapped_column(Integer, default=16, nullable=False)
    resource_requirements: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    innovation_opportunities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    research_direction: Mapped[str | None] = mapped_column(Text, nullable=True)
    risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    expected_outcome: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(32), default="CANDIDATE", nullable=False, index=True)
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    generation_mode: Mapped[str] = mapped_column(String(64), default="manual", nullable=False)
    generation_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    versions: Mapped[list["ProjectVersion"]] = relationship("ProjectVersion", back_populates="project", cascade="all, delete-orphan")
    evaluations: Mapped[list["ProjectEvaluation"]] = relationship("ProjectEvaluation", back_populates="project", cascade="all, delete-orphan")
    architectures: Mapped[list["ProjectArchitecture"]] = relationship("ProjectArchitecture", back_populates="project", cascade="all, delete-orphan")
    mvp_scopes: Mapped[list["ProjectMVP"]] = relationship("ProjectMVP", back_populates="project", cascade="all, delete-orphan")
    roadmaps: Mapped[list["Roadmap"]] = relationship("Roadmap", back_populates="project", cascade="all, delete-orphan")


class ProjectVersion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_versions"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    change_summary: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="versions")


class ProjectEvaluation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_evaluations"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    evaluator_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    weights: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    criterion_scores: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    explanations: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    evidence_summary: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    limitations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    scoring_method: Mapped[str] = mapped_column(String(64), default="heuristic_weighted_rubric", nullable=False)

    project: Mapped[Project] = relationship("Project", back_populates="evaluations")


class ProjectComparison(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_comparisons"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), default="Project Comparison", nullable=False)
    project_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    weights: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    comparison_matrix: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    recommended_project_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProjectArchitecture(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_architectures"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    system_architecture: Mapped[str] = mapped_column(Text, nullable=False)
    component_architecture: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    frontend_architecture: Mapped[str] = mapped_column(Text, nullable=False)
    backend_architecture: Mapped[str] = mapped_column(Text, nullable=False)
    database_design: Mapped[str] = mapped_column(Text, nullable=False)
    api_structure: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    data_flow: Mapped[str] = mapped_column(Text, nullable=False)
    ai_pipeline: Mapped[str] = mapped_column(Text, nullable=False)
    deployment_architecture: Mapped[str] = mapped_column(Text, nullable=False)
    security_architecture: Mapped[str] = mapped_column(Text, nullable=False)
    mermaid_diagrams: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    generation_mode: Mapped[str] = mapped_column(String(64), default="heuristic", nullable=False)
    mentor_review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="architectures")


class ProjectMVP(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_mvp"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    must_have: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    should_have: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    could_have: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    out_of_scope: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    constraints_summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    generation_mode: Mapped[str] = mapped_column(String(64), default="heuristic", nullable=False)

    project: Mapped[Project] = relationship("Project", back_populates="mvp_scopes")


class Roadmap(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "roadmaps"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), default="Primary Development Roadmap", nullable=False)
    roadmap_type: Mapped[str] = mapped_column(String(32), default="ORIGINAL", nullable=False)  # ORIGINAL | RECOMMENDED | ACTIVE
    total_weeks: Mapped[int] = mapped_column(Integer, default=16, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    parent_roadmap_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("roadmaps.id", ondelete="SET NULL"), nullable=True)
    adaptation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="roadmaps")
    roadmap_tasks: Mapped[list["RoadmapTask"]] = relationship("RoadmapTask", back_populates="roadmap", cascade="all, delete-orphan")


class RoadmapTask(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "roadmap_tasks"

    roadmap_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    milestone_title: Mapped[str] = mapped_column(String(180), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    dependencies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    estimated_hours: Mapped[float] = mapped_column(Float, default=8.0, nullable=False)
    priority: Mapped[str] = mapped_column(String(24), default="MEDIUM", nullable=False)
    responsible_role: Mapped[str] = mapped_column(String(80), default="Full-Stack Developer", nullable=False)
    deliverables: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="PLANNED", nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    roadmap: Mapped[Roadmap] = relationship("Roadmap", back_populates="roadmap_tasks")
