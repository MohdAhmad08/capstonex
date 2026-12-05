import uuid
from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field


class ProjectGenerateRequest(BaseModel):
    skills: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    team_size: int = Field(default=4, ge=1, le=10)
    duration_weeks: int = Field(default=16, ge=4, le=52)
    budget: str = Field(default="Free / Open Source")
    difficulty: str = Field(default="Intermediate")
    domain: str = Field(default="AI & Software Engineering")
    resources: list[str] = Field(default_factory=list)
    research_goals: Optional[str] = None
    count: int = Field(default=3, ge=1, le=5)


class ProjectCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    problem_statement: str = Field(min_length=10)
    proposed_solution: str = Field(min_length=10)
    target_users: str = Field(min_length=2, max_length=255)
    domain: str = Field(min_length=2, max_length=120)
    required_skills: list[str] = Field(default_factory=list)
    technology_stack: list[str] = Field(default_factory=list)
    difficulty: str = Field(default="Intermediate")
    estimated_duration_weeks: int = Field(default=16, ge=4, le=52)
    resource_requirements: list[str] = Field(default_factory=list)
    innovation_opportunities: list[str] = Field(default_factory=list)
    research_direction: Optional[str] = None
    risks: list[str] = Field(default_factory=list)
    expected_outcome: Optional[str] = None
    team_id: Optional[uuid.UUID] = None


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    problem_statement: Optional[str] = None
    proposed_solution: Optional[str] = None
    target_users: Optional[str] = None
    domain: Optional[str] = None
    required_skills: Optional[list[str]] = None
    technology_stack: Optional[list[str]] = None
    difficulty: Optional[str] = None
    estimated_duration_weeks: Optional[int] = Field(default=None, ge=4, le=52)
    status: Optional[str] = None
    team_id: Optional[uuid.UUID] = None
    change_summary: Optional[str] = None


class ProjectOut(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    team_id: Optional[uuid.UUID] = None
    title: str
    problem_statement: str
    proposed_solution: str
    target_users: str
    domain: str
    required_skills: list[str]
    technology_stack: list[str]
    difficulty: str
    estimated_duration_weeks: int
    resource_requirements: list[str]
    innovation_opportunities: list[str]
    research_direction: Optional[str] = None
    risks: list[str]
    expected_outcome: Optional[str] = None
    status: str
    is_selected: bool
    generation_mode: str
    generation_metadata: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EvaluationRequest(BaseModel):
    project_id: uuid.UUID
    weights: Optional[dict[str, float]] = None


class EvaluationOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    overall_score: float
    weights: dict[str, float]
    criterion_scores: dict[str, float]
    explanations: dict[str, str]
    evidence_summary: list[str]
    confidence: float
    limitations: list[str]
    scoring_method: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CompareRequest(BaseModel):
    project_ids: list[uuid.UUID] = Field(min_length=2, max_length=5)
    title: str = Field(default="Capstone Candidate Comparison")
    weights: Optional[dict[str, float]] = None


class CompareOut(BaseModel):
    id: uuid.UUID
    title: str
    project_ids: list[str]
    weights: dict[str, float]
    comparison_matrix: dict
    recommended_project_id: Optional[str] = None
    rationale: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ArchitectureOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    version: int
    system_architecture: str
    component_architecture: dict
    frontend_architecture: str
    backend_architecture: str
    database_design: str
    api_structure: list
    data_flow: str
    ai_pipeline: str
    deployment_architecture: str
    security_architecture: str
    mermaid_diagrams: dict
    generation_mode: str
    mentor_review_notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MVPUpdate(BaseModel):
    must_have: list[dict]
    should_have: list[dict]
    could_have: list[dict]
    out_of_scope: list[dict]


class MVPOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    must_have: list
    should_have: list
    could_have: list
    out_of_scope: list
    constraints_summary: dict
    generation_mode: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class RoadmapTaskOut(BaseModel):
    id: uuid.UUID
    roadmap_id: uuid.UUID
    week_number: int
    milestone_title: str
    title: str
    description: Optional[str] = None
    dependencies: list[str]
    estimated_hours: float
    priority: str
    responsible_role: str
    deliverables: list[str]
    status: str
    due_date: Optional[date] = None

    model_config = {"from_attributes": True}


class RoadmapTaskUpdate(BaseModel):
    week_number: Optional[int] = Field(default=None, ge=1, le=52)
    title: Optional[str] = None
    description: Optional[str] = None
    estimated_hours: Optional[float] = Field(default=None, ge=0.5, le=200)
    priority: Optional[str] = None
    responsible_role: Optional[str] = None
    status: Optional[str] = None
    dependencies: Optional[list[str]] = None
    deliverables: Optional[list[str]] = None


class RoadmapOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    roadmap_type: str
    total_weeks: int
    is_active: bool
    is_approved: bool
    parent_roadmap_id: Optional[uuid.UUID] = None
    adaptation_reason: Optional[str] = None
    roadmap_tasks: list[RoadmapTaskOut] = Field(default_factory=list)
    created_at: datetime

    model_config = {"from_attributes": True}
