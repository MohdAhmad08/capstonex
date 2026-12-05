import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token_raw,
    get_current_user,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.user import PasswordResetToken, RefreshToken, Role, User
from app.models.profile import StudentProfile
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.services.audit import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _issue_token_pair(db: Session, user: User, request: Request) -> TokenResponse:
    settings = get_settings()
    access = create_access_token(user.id, user.role, user.email)
    raw_refresh = create_refresh_token_raw()
    refresh_rec = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        user_agent=(request.headers.get("user-agent") or "")[:250],
        ip_address=request.client.host if request.client else None,
    )
    db.add(refresh_rec)
    db.commit()
    return TokenResponse(
        access_token=access,
        refresh_token=raw_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = payload.email.lower().strip()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    role_obj = db.query(Role).filter(Role.name == payload.role).first()
    user = User(
        email=email_norm,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        role_id=role_obj.id if role_obj else None,
        is_active=True,
        is_verified=False,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    if payload.role in ("STUDENT", "TEAM_MEMBER"):
        db.add(StudentProfile(user_id=user.id, completion_percentage=10.0))

    db.commit()
    db.refresh(user)
    record_audit_log(
        db,
        action="USER_REGISTERED",
        resource_type="user",
        user_id=user.id,
        resource_id=str(user.id),
        details={"role": user.role},
        ip_address=request.client.host if request.client else None,
    )
    return _issue_token_pair(db, user, request)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email_norm, User.is_deleted == False).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit_log(
            db,
            action="LOGIN_FAILED",
            resource_type="auth",
            details={"email": email_norm},
            ip_address=request.client.host if request.client else None,
            status="failure",
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    record_audit_log(
        db,
        action="USER_LOGIN",
        resource_type="auth",
        user_id=user.id,
        resource_id=str(user.id),
        ip_address=request.client.host if request.client else None,
    )
    return _issue_token_pair(db, user, request)


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    hashed = hash_token(payload.refresh_token)
    rec = db.query(RefreshToken).filter(RefreshToken.token_hash == hashed, RefreshToken.revoked == False).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or revoked refresh token")

    exp = rec.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        rec.revoked = True
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has expired")

    user = db.query(User).filter(User.id == rec.user_id, User.is_deleted == False, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    rec.revoked = True
    db.commit()
    return _issue_token_pair(db, user, request)


@router.post("/logout")
def logout(
    payload: LogoutRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.refresh_token:
        rec = db.query(RefreshToken).filter(
            RefreshToken.token_hash == hash_token(payload.refresh_token),
            RefreshToken.user_id == current_user.id,
        ).first()
        if rec:
            rec.revoked = True
    else:
        db.query(RefreshToken).filter(RefreshToken.user_id == current_user.id, RefreshToken.revoked == False).update({"revoked": True})
    db.commit()
    record_audit_log(
        db,
        action="USER_LOGOUT",
        resource_type="auth",
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email_norm, User.is_deleted == False).first()
    if user:
        raw_token = secrets.token_urlsafe(32)
        rec = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
        db.add(rec)
        db.commit()
        record_audit_log(db, action="PASSWORD_RESET_REQUESTED", resource_type="user", user_id=user.id)
        settings = get_settings()
        response = {"message": "If an account exists for that email, reset instructions have been issued."}
        if settings.APP_ENV == "development":
            response["dev_reset_token"] = raw_token
        return response
    return {"message": "If an account exists for that email, reset instructions have been issued."}


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    rec = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == hash_token(payload.token),
        PasswordResetToken.used == False,
    ).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or used reset token")

    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired")

    user = db.query(User).filter(User.id == rec.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.password_hash = hash_password(payload.new_password)
    rec.used = True
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({"revoked": True})
    db.commit()
    record_audit_log(db, action="PASSWORD_RESET_COMPLETED", resource_type="user", user_id=user.id)
    return {"message": "Password updated successfully"}


@router.post("/demo-seed")
def trigger_demo_seed(db: Session = Depends(get_db)):
    from app.db.seed import seed_demo_accounts

    settings = get_settings()
    if settings.APP_ENV == "production":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Demo seeding is disabled in production")
    accounts = seed_demo_accounts(db)
    return {"message": "Demo accounts initialized", "accounts": accounts}
