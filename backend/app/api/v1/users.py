import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.user import AuditLog, PlatformConfig, Role, User
from app.schemas.auth import AuditLogOut, UserOut, UserRoleUpdate
from app.services.audit import record_audit_log

router = APIRouter(prefix="/users", tags=["Users & Administration"])


@router.get("", response_model=list[UserOut])
def list_users(
    role: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    q = db.query(User).filter(User.is_deleted == False)
    if role:
        q = q.filter(User.role == role.upper())
    return q.order_by(User.created_at.desc()).offset(offset).limit(limit).all()


@router.patch("/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: uuid.UUID,
    payload: UserRoleUpdate,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    role_obj = db.query(Role).filter(Role.name == payload.role).first()
    user.role = payload.role
    user.role_id = role_obj.id if role_obj else user.role_id
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    record_audit_log(
        db,
        action="USER_ROLE_UPDATED",
        resource_type="user",
        user_id=current_user.id,
        resource_id=str(user.id),
        details={"new_role": user.role, "is_active": user.is_active},
    )
    return user


@router.get("/audit-logs", response_model=list[AuditLogOut])
def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=300),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/platform-config")
def get_platform_config(
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    configs = db.query(PlatformConfig).all()
    return [{"key": c.key, "value": c.value, "description": c.description, "updated_at": c.updated_at} for c in configs]


@router.put("/platform-config/{key}")
def update_platform_config(
    key: str,
    body: dict,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    cfg = db.query(PlatformConfig).filter(PlatformConfig.key == key).first()
    if not cfg:
        cfg = PlatformConfig(key=key, value=body.get("value", {}), description=body.get("description"))
        db.add(cfg)
    else:
        cfg.value = body.get("value", cfg.value)
        if "description" in body:
            cfg.description = body["description"]
    db.commit()
    record_audit_log(db, action="PLATFORM_CONFIG_UPDATED", resource_type="platform_config", user_id=current_user.id, resource_id=key)
    return {"key": cfg.key, "value": cfg.value, "description": cfg.description}
