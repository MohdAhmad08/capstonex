import uuid
from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class TeamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: Optional[str] = None
    project_id: Optional[uuid.UUID] = None


class TeamInviteRequest(BaseModel):
    email: EmailStr
    team_role: str = Field(default="MEMBER", max_length=64)


class TeamJoinRequest(BaseModel):
    invite_code: str = Field(min_length=4, max_length=32)
    team_role: str = Field(default="MEMBER", max_length=64)


class TeamMemberUpdate(BaseModel):
    team_role: str = Field(min_length=2, max_length=64)


class TeamMemberOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    team_role: str
    status: str


class TeamOut(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    owner_id: uuid.UUID
    invite_code: str
    members: list[TeamMemberOut] = Field(default_factory=list)
    created_at: datetime


class TaskCreate(BaseModel):
    project_id: uuid.UUID
    team_id: Optional[uuid.UUID] = None
    milestone_id: Optional[uuid.UUID] = None
    assignee_id: Optional[uuid.UUID] = None
    title: str = Field(min_length=2, max_length=200)
    description: Optional[str] = None
    status: str = Field(default="TODO")
    priority: str = Field(default="MEDIUM")
    due_date: Optional[date] = None
    tags: list[str] = Field(default_factory=list)


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    assignee_id: Optional[uuid.UUID] = None
    milestone_id: Optional[uuid.UUID] = None
    due_date: Optional[date] = None
    position: Optional[int] = None
    tags: Optional[list[str]] = None


class TaskCommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class TaskCommentOut(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    author_id: uuid.UUID
    author_name: str
    content: str
    created_at: datetime


class TaskOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    team_id: Optional[uuid.UUID] = None
    milestone_id: Optional[uuid.UUID] = None
    assignee_id: Optional[uuid.UUID] = None
    assignee_name: Optional[str] = None
    created_by: uuid.UUID
    title: str
    description: Optional[str] = None
    status: str
    priority: str
    due_date: Optional[date] = None
    position: int
    tags: list[str]
    comments: list[TaskCommentOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class MilestoneCreate(BaseModel):
    project_id: uuid.UUID
    team_id: Optional[uuid.UUID] = None
    title: str = Field(min_length=2, max_length=180)
    description: Optional[str] = None
    due_date: Optional[date] = None
    order_index: int = Field(default=1, ge=1)


class MilestoneUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[date] = None
    status: Optional[str] = None


class MilestoneApprovalRequest(BaseModel):
    decision: str = Field(pattern="^(APPROVED|CHANGES_REQUESTED)$")
    notes: Optional[str] = None


class MilestoneOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    team_id: Optional[uuid.UUID] = None
    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None
    status: str
    order_index: int
    approved_by: Optional[uuid.UUID] = None
    approved_at: Optional[datetime] = None
    approval_notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MentorInviteRequest(BaseModel):
    project_id: uuid.UUID
    mentor_email: EmailStr
    mentor_role: str = Field(default="MENTOR", pattern="^(FACULTY|MENTOR)$")


class FeedbackCreate(BaseModel):
    project_id: uuid.UUID
    milestone_id: Optional[uuid.UUID] = None
    category: str = Field(default="GENERAL")
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    content: str = Field(min_length=3, max_length=4000)


class FeedbackOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    author_id: uuid.UUID
    author_name: Optional[str] = None
    author_role: Optional[str] = None
    milestone_id: Optional[uuid.UUID] = None
    category: str
    rating: Optional[int] = None
    content: str
    is_resolved: bool
    created_at: datetime


class NotificationOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    message: str
    category: str
    is_read: bool
    link: Optional[str] = None
    payload: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class MentorRequestCreate(BaseModel):
    project_id: Optional[uuid.UUID] = None
    mentor_id: Optional[uuid.UUID] = None
    subject: str = Field(min_length=3, max_length=200)
    category: str = Field(default="GENERAL", max_length=64)
    priority: str = Field(default="MEDIUM", pattern="^(LOW|MEDIUM|HIGH|URGENT)$")
    description: str = Field(min_length=5, max_length=5000)


class MentorRequestReplyCreate(BaseModel):
    content: str = Field(min_length=2, max_length=4000)


class MentorRequestStatusUpdate(BaseModel):
    status: str = Field(pattern="^(OPEN|IN_REVIEW|REPLIED|RESOLVED)$")


class MentorRequestReplyOut(BaseModel):
    id: uuid.UUID
    request_id: uuid.UUID
    author_id: uuid.UUID
    author_name: str
    author_role: str
    content: str
    created_at: datetime


class MentorRequestOut(BaseModel):
    id: uuid.UUID
    project_id: Optional[uuid.UUID] = None
    project_title: Optional[str] = None
    student_id: uuid.UUID
    student_name: str
    student_email: str
    mentor_id: Optional[uuid.UUID] = None
    mentor_name: Optional[str] = None
    mentor_email: Optional[str] = None
    subject: str
    category: str
    priority: str
    description: str
    status: str
    replies: list[MentorRequestReplyOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
