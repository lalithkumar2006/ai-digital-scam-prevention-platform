from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user, get_user_roles
from app.core.config import get_settings
from app.core.redis_client import cache_backend
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.session import SessionLocal, get_db
from app.models.entities import Role, User, UserRole
from app.schemas.schemas import (
    AuthTokenResponse,
    LoginRequest,
    LogoutRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    UserOut,
)
from app.services.audit_service import enqueue_outbox_event, record_audit
from excel_integration.sync_engine import process_outbox_events

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        full_name=user.full_name,
        email=user.email,
        account_status=user.account_status,
        is_verified=user.is_verified,
        roles=get_user_roles(user),
        created_at=user.created_at,
        updated_at=user.updated_at,
        last_login_at=user.last_login_at,
    )


def _bg_flush_excel() -> None:
    with SessionLocal() as bg_db:
        process_outbox_events(bg_db)


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    email_norm = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user_role = db.query(Role).filter(Role.name == "user").first()
    if not user_role:
        user_role = Role(name="user", description="Standard user role")
        db.add(user_role)
        db.flush()

    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        password_hash=hash_password(payload.password),
        account_status="active",
        is_verified=True,
    )
    db.add(user)
    db.flush()

    db.add(UserRole(user_id=user.id, role_id=user_role.id))
    db.flush()

    enqueue_outbox_event(
        db,
        worksheet="Users",
        record_id=str(user.id),
        operation="UPSERT",
        row_payload={
            "User ID": str(user.id),
            "Full Name": user.full_name,
            "Email": user.email,
            "Role": "user",
            "Account Status": user.account_status,
            "Created Date": user.created_at.isoformat(),
            "Last Updated": user.updated_at.isoformat(),
        },
        source_version=user.row_version,
    )

    record_audit(
        db,
        user_id=user.id,
        action="USER_REGISTERED",
        resource="users",
        resource_id=str(user.id),
        ip_address=get_client_ip(request),
        details={"email": user.email},
    )
    db.commit()
    db.refresh(user)

    background_tasks.add_task(_bg_flush_excel)

    settings = get_settings()
    roles = get_user_roles(user)
    access_token = create_access_token(str(user.id), roles)
    refresh_token, jti, ttl = create_refresh_token(str(user.id))
    cache_backend.set_str(f"rt:{jti}", str(user.id), ttl_seconds=ttl)

    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_serialize_user(user),
    )


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit(
            db,
            user_id=user.id if user else None,
            action="USER_LOGIN_FAILED",
            resource="auth",
            action_status="FAILED",
            ip_address=get_client_ip(request),
            details={"email": email_norm},
            enqueue_excel=False,
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if user.account_status != "active":
        raise HTTPException(status_code=403, detail=f"Account status is '{user.account_status}'")

    user.last_login_at = datetime.now(timezone.utc)
    record_audit(
        db,
        user_id=user.id,
        action="USER_LOGIN",
        resource="auth",
        resource_id=str(user.id),
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)

    settings = get_settings()
    roles = get_user_roles(user)
    access_token = create_access_token(str(user.id), roles)
    refresh_token, jti, ttl = create_refresh_token(str(user.id))
    cache_backend.set_str(f"rt:{jti}", str(user.id), ttl_seconds=ttl)

    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_serialize_user(user),
    )


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_token(payload.refresh_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    if claims.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token type")

    jti = claims.get("jti")
    if not jti or cache_backend.get_str(f"rt:revoked:{jti}"):
        raise HTTPException(status_code=401, detail="Refresh token has been revoked")

    try:
        user_uuid = uuid.UUID(str(claims["sub"]))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Malformed refresh token subject") from exc

    user = db.query(User).filter(User.id == user_uuid).first()
    if not user or user.account_status != "active":
        raise HTTPException(status_code=401, detail="User unavailable or inactive")

    # Rotate old refresh token
    cache_backend.set_str(f"rt:revoked:{jti}", "1", ttl_seconds=86400 * 7)
    settings = get_settings()
    roles = get_user_roles(user)
    new_access = create_access_token(str(user.id), roles)
    new_refresh, new_jti, ttl = create_refresh_token(str(user.id))
    cache_backend.set_str(f"rt:{new_jti}", str(user.id), ttl_seconds=ttl)

    return AuthTokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_serialize_user(user),
    )


@router.post("/logout")
def logout(payload: LogoutRequest, request: Request, db: Session = Depends(get_db)):
    if payload.refresh_token:
        try:
            claims = decode_token(payload.refresh_token)
            jti = claims.get("jti")
            if jti:
                cache_backend.set_str(f"rt:revoked:{jti}", "1", ttl_seconds=86400 * 7)
        except ValueError:
            pass
    record_audit(
        db,
        user_id=None,
        action="USER_LOGOUT",
        resource="auth",
        ip_address=get_client_ip(request),
        enqueue_excel=False,
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.put("/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()

    if payload.new_password:
        if not payload.current_password or not verify_password(
            payload.current_password, current_user.password_hash
        ):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        current_user.password_hash = hash_password(payload.new_password)

    current_user.row_version += 1
    roles_str = ", ".join(get_user_roles(current_user)) or "user"
    enqueue_outbox_event(
        db,
        worksheet="Users",
        record_id=str(current_user.id),
        operation="UPSERT",
        row_payload={
            "User ID": str(current_user.id),
            "Full Name": current_user.full_name,
            "Email": current_user.email,
            "Role": roles_str,
            "Account Status": current_user.account_status,
            "Created Date": current_user.created_at.isoformat(),
            "Last Updated": current_user.updated_at.isoformat(),
        },
        source_version=current_user.row_version,
    )
    record_audit(
        db,
        user_id=current_user.id,
        action="USER_PROFILE_UPDATED",
        resource="users",
        resource_id=str(current_user.id),
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(current_user)
    background_tasks.add_task(_bg_flush_excel)
    return _serialize_user(current_user)
