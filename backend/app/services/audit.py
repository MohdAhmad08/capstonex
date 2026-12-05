import uuid
from typing import Any
from sqlalchemy.orm import Session
from app.models.user import AuditLog
from app.models.team import Notification


def record_audit_log(
    db: Session,
    action: str,
    resource_type: str,
    user_id: uuid.UUID | None = None,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    status: str = "success",
) -> AuditLog:
    log = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
        ip_address=ip_address,
        status=status,
    )
    db.add(log)
    db.commit()
    return log


def create_notification(
    db: Session,
    user_id: uuid.UUID,
    title: str,
    message: str,
    category: str = "INFO",
    link: str | None = None,
    payload: dict[str, Any] | None = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        link=link,
        payload=payload or {},
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif
