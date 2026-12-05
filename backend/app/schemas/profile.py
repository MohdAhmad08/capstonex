import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class SkillInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(default="General", max_length=64)
    proficiency_level: str = Field(default="Intermediate", max_length=32)
    years_experience: float = Field(default=1.0, ge=0.0, le=30.0)


class StudentSkillOut(BaseModel):
    id: uuid.UUID
    skill_name: str
    category: str
    proficiency_level: str
    years_experience: float


class ProfileUpdate(BaseModel):
    university: Optional[str] = Field(default=None, max_length=180)
    course: Optional[str] = Field(default=None, max_length=120)
    branch: Optional[str] = Field(default=None, max_length=120)
    year: Optional[str] = Field(default=None, max_length=32)
    bio: Optional[str] = None

    programming_languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    databases: list[str] = Field(default_factory=list)
    ai_ml_skills: list[str] = Field(default_factory=list)
    cloud_skills: list[str] = Field(default_factory=list)
    cybersecurity_skills: list[str] = Field(default_factory=list)

    interests: list[str] = Field(default_factory=list)
    preferred_domain: Optional[str] = Field(default=None, max_length=120)
    project_duration_weeks: int = Field(default=16, ge=4, le=52)
    team_size: int = Field(default=4, ge=1, le=10)
    budget_tier: str = Field(default="Free / Open Source", max_length=64)
    available_resources: list[str] = Field(default_factory=list)
    difficulty_preference: str = Field(default="Intermediate", max_length=32)
    research_goals: Optional[str] = None
    career_goals: Optional[str] = None
    skills: Optional[list[SkillInput]] = None


class ProfileOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    university: Optional[str] = None
    course: Optional[str] = None
    branch: Optional[str] = None
    year: Optional[str] = None
    bio: Optional[str] = None

    programming_languages: list[str]
    frameworks: list[str]
    databases: list[str]
    ai_ml_skills: list[str]
    cloud_skills: list[str]
    cybersecurity_skills: list[str]

    interests: list[str]
    preferred_domain: Optional[str] = None
    project_duration_weeks: int
    team_size: int
    budget_tier: str
    available_resources: list[str]
    difficulty_preference: str
    research_goals: Optional[str] = None
    career_goals: Optional[str] = None
    completion_percentage: float
    skills: list[StudentSkillOut] = Field(default_factory=list)
    updated_at: datetime

    model_config = {"from_attributes": True}
