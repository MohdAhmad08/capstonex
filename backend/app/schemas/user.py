import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field
from app.models.user import RoleName


class UserOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_email_verified: bool
    created_at: datetime
    last_login_at: datetime | None = None


class UserRoleUpdate(BaseModel):
    role: RoleName
    is_active: bool | None = None


class NotificationOut(BaseModel):
    id: uuid.UUID
    title: str
    message: str
    category: str
    link: str | None = None
    is_read: bool
    created_at: datetime


class AuditLogOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    ip_address: str | None = None
    details: dict
    created_at: datetime


class PlatformConfigUpsert(BaseModel):
    key: str = Field(min_length=2, max_length=100)
    value: dict
    description: str | None = None


class PlatformConfigOut(BaseModel):
    id: uuid.UUID
    key: str
    value: dict
    description: str | None = None
    updated_at: datetime
