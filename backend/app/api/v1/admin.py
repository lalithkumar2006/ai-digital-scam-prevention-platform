from typing import Optional
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_user_roles, require_roles
from app.core.config import get_settings
from app.core.redis_client import cache_backend
from app.db.session import SessionLocal, check_database_health, get_db
from app.models.entities import (
    ApiIntegrationLog,
    AuditLog,
    ModelEvaluation,
    ModelVersion,
    Role,
    SystemSetting,
    Threat,
    ThreatReport,
    ThreatSource,
    User,
    UserRole,
)
from app.schemas.schemas import (
    ApiIntegrationLogOut,
    AuditLogOut,
    ModelEvaluationOut,
    PaginatedResponse,
    ReportReviewUpdate,
    SystemSettingOut,
    SystemSettingUpdate,
    ThreatOut,
    ThreatReportOut,
    ThreatVerifyUpdate,
    UserOut,
    UserRoleUpdate,
    UserStatusUpdate,
)
from app.services.audit_service import create_notification, enqueue_outbox_event, record_audit
from app.services.ml_engine import ml_engine
from excel_integration.sync_engine import process_outbox_events

router = APIRouter(prefix="/admin", tags=["Administration"])


def _bg_flush_excel() -> None:
    with SessionLocal() as bg_db:
        process_outbox_events(bg_db)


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


@router.get("/health")
def system_health(
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    key_map = {
        "Google Safe Browsing": bool(settings.GOOGLE_SAFE_BROWSING_API_KEY),
        "URLhaus": bool(settings.URLHAUS_AUTH_KEY),
        "PhishTank": bool(settings.PHISHTANK_APP_KEY),
        "AbuseIPDB": bool(settings.ABUSEIPDB_API_KEY),
        "VirusTotal": bool(settings.VIRUSTOTAL_API_KEY),
        "OpenPhish": bool(settings.OPENPHISH_FEED_URL),
        "CERT-In": bool(settings.CERT_IN_FEED_URL),
    }
    sources = db.query(ThreatSource).all()
    providers = []
    for src in sources:
        if src.name == "Community Report":
            continue
        configured = key_map.get(src.name, True)
        status_val = src.availability_status
        if not configured:
            status_val = "UNCONFIGURED"
        elif status_val == "UNCONFIGURED":
            status_val = "AVAILABLE"
        providers.append(
            {
                "name": src.name,
                "configured": configured,
                "availability_status": status_val,
                "last_checked_at": src.last_checked_at,
            }
        )

    return {
        "status": "operational",
        "database": check_database_health(),
        "redis": cache_backend.health_status(),
        "ml_engine": ml_engine.health_status(),
        "excel_worker": "healthy (outbox & scheduled reconciliation active)",
        "providers": providers,
    }


@router.get("/users", response_model=PaginatedResponse[UserOut])
def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    search: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(User.email.ilike(like) | User.full_name.ilike(like))
    if status:
        query = query.filter(User.account_status == status)
    total = query.count()
    rows = query.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(items=[_serialize_user(u) for u in rows], total=total, page=page, page_size=page_size)


@router.patch("/users/{user_id}/status", response_model=UserOut)
def update_user_status(
    user_id: str,
    payload: UserStatusUpdate,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    try:
        u_uuid = uuid.UUID(user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid user ID") from exc

    user = db.query(User).filter(User.id == u_uuid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id and payload.account_status != "active":
        raise HTTPException(status_code=400, detail="Administrators cannot suspend their own active session")

    user.account_status = payload.account_status
    user.row_version += 1
    roles_str = ", ".join(get_user_roles(user)) or "user"

    enqueue_outbox_event(
        db,
        worksheet="Users",
        record_id=str(user.id),
        operation="UPSERT",
        row_payload={
            "User ID": str(user.id),
            "Full Name": user.full_name,
            "Email": user.email,
            "Role": roles_str,
            "Account Status": user.account_status,
            "Created Date": user.created_at.isoformat(),
            "Last Updated": user.updated_at.isoformat(),
        },
        source_version=user.row_version,
    )
    record_audit(
        db,
        user_id=current_user.id,
        action="ADMIN_USER_STATUS_UPDATED",
        resource="users",
        resource_id=str(user.id),
        ip_address=get_client_ip(request),
        details={"new_status": payload.account_status},
    )
    db.commit()
    db.refresh(user)
    background_tasks.add_task(_bg_flush_excel)
    return _serialize_user(user)


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: str,
    payload: UserRoleUpdate,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    try:
        u_uuid = uuid.UUID(user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid user ID") from exc

    user = db.query(User).filter(User.id == u_uuid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role_obj = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role_obj:
        role_obj = Role(name=payload.role_name)
        db.add(role_obj)
        db.flush()

    db.query(UserRole).filter(UserRole.user_id == user.id).delete()
    db.add(UserRole(user_id=user.id, role_id=role_obj.id))
    user.row_version += 1

    enqueue_outbox_event(
        db,
        worksheet="Users",
        record_id=str(user.id),
        operation="UPSERT",
        row_payload={
            "User ID": str(user.id),
            "Full Name": user.full_name,
            "Email": user.email,
            "Role": payload.role_name,
            "Account Status": user.account_status,
            "Created Date": user.created_at.isoformat(),
            "Last Updated": user.updated_at.isoformat(),
        },
        source_version=user.row_version,
    )
    record_audit(
        db,
        user_id=current_user.id,
        action="ADMIN_USER_ROLE_UPDATED",
        resource="user_roles",
        resource_id=str(user.id),
        ip_address=get_client_ip(request),
        details={"role": payload.role_name},
    )
    db.commit()
    db.refresh(user)
    background_tasks.add_task(_bg_flush_excel)
    return _serialize_user(user)


@router.get("/reports", response_model=PaginatedResponse[ThreatReportOut])
def list_all_reports(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    status: Optional[str] = None,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    query = db.query(ThreatReport)
    if status:
        query = query.filter(ThreatReport.report_status == status)
    total = query.count()
    rows = query.order_by(ThreatReport.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(
        items=[
            ThreatReportOut(
                id=str(r.id),
                submitted_by=str(r.submitted_by),
                threat_type=r.threat_type,
                target_indicator=r.target_indicator,
                description=r.description,
                evidence_reference=r.evidence_reference,
                report_status=r.report_status,
                reviewed_by=str(r.reviewed_by) if r.reviewed_by else None,
                reviewer_notes=r.reviewer_notes,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.patch("/reports/{report_id}", response_model=ThreatReportOut)
def review_threat_report(
    report_id: str,
    payload: ReportReviewUpdate,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    try:
        r_uuid = uuid.UUID(report_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid report ID") from exc

    rep = db.query(ThreatReport).filter(ThreatReport.id == r_uuid).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Threat report not found")

    rep.report_status = payload.report_status
    rep.reviewed_by = current_user.id
    rep.reviewer_notes = payload.reviewer_notes
    rep.row_version += 1

    # Promote verified community report to Threat IOC registry automatically
    if payload.report_status == "verified":
        ind_type = "url" if "://" in rep.target_indicator else ("email" if "@" in rep.target_indicator else "indicator")
        existing = (
            db.query(Threat)
            .filter(Threat.indicator_type == ind_type, Threat.indicator_value == rep.target_indicator)
            .first()
        )
        src = db.query(ThreatSource).filter(ThreatSource.name == "Community Report").first()
        if not existing:
            thr = Threat(
                source_id=src.id if src else None,
                indicator_type=ind_type,
                indicator_value=rep.target_indicator,
                threat_category=rep.threat_type,
                reputation="malicious",
                severity_score=85.0,
                verification_status="verified",
            )
            db.add(thr)
            db.flush()
            enqueue_outbox_event(
                db,
                worksheet="Threat Intelligence",
                record_id=str(thr.id),
                operation="UPSERT",
                row_payload={
                    "Threat ID": str(thr.id),
                    "Indicator Type": thr.indicator_type,
                    "Indicator Value": thr.indicator_value,
                    "Threat Category": thr.threat_category,
                    "Threat Source": "Community Report",
                    "Reputation": thr.reputation,
                    "Verification Status": thr.verification_status,
                    "First Seen": thr.first_seen.isoformat(),
                    "Last Updated": thr.last_updated.isoformat(),
                },
                source_version=thr.row_version,
            )

    enqueue_outbox_event(
        db,
        worksheet="Threat Reports",
        record_id=str(rep.id),
        operation="UPSERT",
        row_payload={
            "Report ID": str(rep.id),
            "Submitted By": str(rep.submitted_by),
            "Threat Type": rep.threat_type,
            "Description": rep.description,
            "Evidence Reference": rep.evidence_reference or "",
            "Report Status": rep.report_status,
            "Reviewed By": str(current_user.id),
            "Submission Date": rep.created_at.isoformat(),
        },
        source_version=rep.row_version,
    )
    create_notification(
        db,
        user_id=rep.submitted_by,
        notification_type="REPORT_UPDATE",
        title=f"Threat report marked '{rep.report_status}'",
        message=f"Your threat report ({rep.target_indicator[:80]}) was reviewed and marked {rep.report_status}.",
    )
    record_audit(
        db,
        user_id=current_user.id,
        action="ADMIN_THREAT_REPORT_REVIEWED",
        resource="threat_reports",
        resource_id=str(rep.id),
        ip_address=get_client_ip(request),
        details={"status": payload.report_status},
    )
    db.commit()
    db.refresh(rep)
    background_tasks.add_task(_bg_flush_excel)

    return ThreatReportOut(
        id=str(rep.id),
        submitted_by=str(rep.submitted_by),
        threat_type=rep.threat_type,
        target_indicator=rep.target_indicator,
        description=rep.description,
        evidence_reference=rep.evidence_reference,
        report_status=rep.report_status,
        reviewed_by=str(rep.reviewed_by) if rep.reviewed_by else None,
        reviewer_notes=rep.reviewer_notes,
        created_at=rep.created_at,
        updated_at=rep.updated_at,
    )


@router.patch("/threats/{threat_id}", response_model=ThreatOut)
def verify_threat(
    threat_id: str,
    payload: ThreatVerifyUpdate,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    try:
        t_uuid = uuid.UUID(threat_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid threat ID") from exc

    thr = db.query(Threat).filter(Threat.id == t_uuid).first()
    if not thr:
        raise HTTPException(status_code=404, detail="Threat not found")

    thr.verification_status = payload.verification_status
    if payload.reputation:
        thr.reputation = payload.reputation
    if payload.threat_category:
        thr.threat_category = payload.threat_category
    thr.row_version += 1

    enqueue_outbox_event(
        db,
        worksheet="Threat Intelligence",
        record_id=str(thr.id),
        operation="UPSERT",
        row_payload={
            "Threat ID": str(thr.id),
            "Indicator Type": thr.indicator_type,
            "Indicator Value": thr.indicator_value,
            "Threat Category": thr.threat_category,
            "Threat Source": thr.source.name if thr.source else "Internal",
            "Reputation": thr.reputation,
            "Verification Status": thr.verification_status,
            "First Seen": thr.first_seen.isoformat(),
            "Last Updated": thr.last_updated.isoformat(),
        },
        source_version=thr.row_version,
    )
    record_audit(
        db,
        user_id=current_user.id,
        action="ADMIN_THREAT_VERIFIED",
        resource="threats",
        resource_id=str(thr.id),
        ip_address=get_client_ip(request),
        details={"verification_status": thr.verification_status},
    )
    db.commit()
    db.refresh(thr)
    background_tasks.add_task(_bg_flush_excel)

    return ThreatOut(
        id=str(thr.id),
        indicator_type=thr.indicator_type,
        indicator_value=thr.indicator_value,
        threat_category=thr.threat_category,
        threat_source=thr.source.name if thr.source else "Internal",
        reputation=thr.reputation,
        severity_score=float(thr.severity_score),
        verification_status=thr.verification_status,
        first_seen=thr.first_seen,
        last_updated=thr.last_updated,
    )


@router.get("/models")
def list_model_evaluations(
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ModelEvaluation, ModelVersion)
        .join(ModelVersion, ModelEvaluation.model_version_id == ModelVersion.id)
        .order_by(ModelVersion.domain.asc(), ModelEvaluation.f1_score.desc())
        .all()
    )
    return {
        "models": [
            ModelEvaluationOut(
                id=str(mv.id),
                domain=mv.domain,
                model_name=mv.model_name,
                version_tag=mv.version_tag,
                is_active=mv.is_active,
                dataset_name=ev.dataset_name,
                sample_count=ev.sample_count,
                accuracy=float(ev.accuracy),
                precision_score=float(ev.precision_score),
                recall_score=float(ev.recall_score),
                f1_score=float(ev.f1_score),
                roc_auc=float(ev.roc_auc),
                pr_auc=float(ev.pr_auc),
                confusion_matrix=ev.confusion_matrix,
                evaluated_at=ev.evaluated_at,
            )
            for ev, mv in rows
        ]
    }


@router.post("/models/{model_version_id}/activate")
def activate_model_version(
    model_version_id: str,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    try:
        m_uuid = uuid.UUID(model_version_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid model version ID") from exc

    mv = db.query(ModelVersion).filter(ModelVersion.id == m_uuid).first()
    if not mv:
        raise HTTPException(status_code=404, detail="Model version not found")

    siblings = db.query(ModelVersion).filter(ModelVersion.domain == mv.domain).all()
    for sib in siblings:
        sib.is_active = sib.id == mv.id

    ml_engine.set_active_bundle(mv.domain, mv.artifact_path)
    record_audit(
        db,
        user_id=current_user.id,
        action="ADMIN_MODEL_ACTIVATED",
        resource="model_versions",
        resource_id=str(mv.id),
        ip_address=get_client_ip(request),
        details={"domain": mv.domain, "model": mv.model_name, "version": mv.version_tag},
    )
    db.commit()
    return {"status": "activated", "domain": mv.domain, "model": mv.model_name}


@router.get("/audit-logs", response_model=PaginatedResponse[AuditLogOut])
def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    resource: Optional[str] = None,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if resource:
        query = query.filter(AuditLog.resource == resource)
    total = query.count()
    rows = query.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(
        items=[
            AuditLogOut(
                id=str(a.id),
                user_id=str(a.user_id) if a.user_id else None,
                action=a.action,
                resource=a.resource,
                resource_id=a.resource_id,
                action_status=a.action_status,
                ip_address=a.ip_address,
                details=a.details,
                created_at=a.created_at,
            )
            for a in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/integration-logs", response_model=PaginatedResponse[ApiIntegrationLogOut])
def list_integration_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    provider: Optional[str] = None,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    query = db.query(ApiIntegrationLog)
    if provider:
        query = query.filter(ApiIntegrationLog.provider == provider)
    total = query.count()
    rows = (
        query.order_by(ApiIntegrationLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(
        items=[
            ApiIntegrationLogOut(
                id=str(l.id),
                provider=l.provider,
                request_type=l.request_type,
                http_status=l.http_status,
                response_status=l.response_status,
                latency_ms=l.latency_ms,
                error_details=l.error_details,
                created_at=l.created_at,
            )
            for l in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/settings")
def get_system_settings(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.setting_key.asc()).all()
    return {
        "settings": [
            SystemSettingOut(
                id=str(s.id),
                setting_key=s.setting_key,
                setting_value="••••••••" if s.is_secret else s.setting_value,
                is_secret=s.is_secret,
                description=s.description,
                updated_at=s.updated_at,
            )
            for s in rows
        ]
    }


@router.put("/settings", response_model=SystemSettingOut)
def update_system_setting(
    payload: SystemSettingUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    row = db.query(SystemSetting).filter(SystemSetting.setting_key == payload.setting_key).first()
    if not row:
        raise HTTPException(status_code=404, detail="Setting key not found")
    if row.is_secret:
        raise HTTPException(status_code=400, detail="Secret keys cannot be edited via REST settings API")

    row.setting_value = payload.setting_value
    row.updated_by = current_user.id
    row.row_version += 1
    record_audit(
        db,
        user_id=current_user.id,
        action="ADMIN_SETTING_UPDATED",
        resource="system_settings",
        resource_id=row.setting_key,
        ip_address=get_client_ip(request),
        details={"value": payload.setting_value},
    )
    db.commit()
    db.refresh(row)
    return SystemSettingOut(
        id=str(row.id),
        setting_key=row.setting_key,
        setting_value=row.setting_value,
        is_secret=row.is_secret,
        description=row.description,
        updated_at=row.updated_at,
    )
