import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class EvidenceValidateRequest(BaseModel):
    project_id: uuid.UUID
    custom_query: Optional[str] = None
    sources: list[str] = Field(default_factory=lambda: ["github", "openalex", "arxiv"])


class EvidenceItemOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    source_name: str
    title: str
    description: Optional[str] = None
    url: str
    publication_date: Optional[str] = None
    repo_metadata: dict
    technologies: list[str]
    similarity_score: float
    retrieved_at: datetime

    model_config = {"from_attributes": True}


class SimilarityReportOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    max_similarity: float
    average_similarity: float
    overlap_level: str
    existing_work: list
    similar_implementations: list
    potential_differentiation: list
    research_opportunities: list
    suggested_improvements: list
    research_analysis: dict
    disclaimer: str
    items: list[EvidenceItemOut] = Field(default_factory=list)
    connector_status: dict = Field(default_factory=dict)
    created_at: datetime


class AIMentorAskRequest(BaseModel):
    project_id: uuid.UUID
    question: str = Field(min_length=3, max_length=4000)
    topic: str = Field(default="architecture")


class AIMentorMessageOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    role: str
    topic: str
    content: str
    references: list
    generation_mode: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SecurityScanRequest(BaseModel):
    project_id: uuid.UUID
    run_local_bandit: bool = True
    target_subpath: Optional[str] = None


class SecurityFindingOut(BaseModel):
    id: uuid.UUID
    assessment_id: uuid.UUID
    category: str
    issue: str
    severity: str
    evidence: str
    affected_component: str
    recommendation: str
    remediation_status: str
    source_tool: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SecurityFindingUpdate(BaseModel):
    remediation_status: str = Field(pattern="^(OPEN|IN_PROGRESS|REMEDIATED|ACCEPTED)$")


class SecurityAssessmentOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    overall_risk_level: str
    score: float
    assets: list
    threats: list
    controls: list
    tools_executed: list
    tools_unavailable: list
    summary: str
    findings: list[SecurityFindingOut] = Field(default_factory=list)
    created_at: datetime

    model_config = {"from_attributes": True}


class GitHubConnectRequest(BaseModel):
    project_id: uuid.UUID
    repo_url: str = Field(min_length=10, max_length=300)


class GitHubActivityOut(BaseModel):
    id: uuid.UUID
    activity_type: str
    external_id: str
    title: str
    author_login: Optional[str] = None
    url: Optional[str] = None
    occurred_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class GitHubConnectionOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    repo_owner: str
    repo_name: str
    repo_url: str
    default_branch: str
    is_private: bool
    stars_count: int
    forks_count: int
    open_issues_count: int
    repo_metadata: dict
    last_synced_at: Optional[datetime] = None
    activities: list[GitHubActivityOut] = Field(default_factory=list)


class RiskAssessmentOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    overall_risk_score: float
    risk_level: str
    analysis_method: str
    risk_items: list
    metrics_snapshot: dict
    recommendations: list
    disclaimer: str
    created_at: datetime

    model_config = {"from_attributes": True}
