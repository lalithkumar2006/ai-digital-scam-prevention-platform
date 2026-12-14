from typing import Optional
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user, get_user_roles
from app.db.session import SessionLocal, get_db
from app.models.entities import Threat, ThreatReport, User
from app.schemas.schemas import (
    PaginatedResponse,
    ThreatIndicatorOut,
    ThreatOut,
    ThreatReportCreate,
    ThreatReportOut,
)
from app.services.audit_service import enqueue_outbox_event, record_audit
from excel_integration.sync_engine import process_outbox_events

router = APIRouter(tags=["Threats & Community Reports"])


def _bg_flush_excel() -> None:
    with SessionLocal() as bg_db:
        process_outbox_events(bg_db)


def _serialize_threat(t: Threat, include_indicators: bool = False) -> ThreatOut:
    return ThreatOut(
        id=str(t.id),
        indicator_type=t.indicator_type,
        indicator_value=t.indicator_value,
        threat_category=t.threat_category,
        threat_source=t.source.name if t.source else "Internal",
        reputation=t.reputation,
        severity_score=float(t.severity_score),
        verification_status=t.verification_status,
        first_seen=t.first_seen,
        last_updated=t.last_updated,
        indicators=[
            ThreatIndicatorOut(key=i.key, value=i.value, confidence=float(i.confidence))
            for i in t.indicators
        ]
        if include_indicators
        else None,
    )


def _serialize_report(r: ThreatReport) -> ThreatReportOut:
    return ThreatReportOut(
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


@router.get("/threats", response_model=PaginatedResponse[ThreatOut])
def list_threats(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    indicator_type: Optional[str] = None,
    verification_status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Threat)
    if indicator_type:
        query = query.filter(Threat.indicator_type == indicator_type)
    if verification_status:
        query = query.filter(Threat.verification_status == verification_status)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            Threat.indicator_value.ilike(like) | Threat.threat_category.ilike(like)
        )

    total = query.count()
    rows = (
        query.order_by(Threat.last_updated.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(
        items=[_serialize_threat(t) for t in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/threats/{threat_id}", response_model=ThreatOut)
def get_threat(
    threat_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        t_uuid = uuid.UUID(threat_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid threat ID") from exc

    t = db.query(Threat).filter(Threat.id == t_uuid).first()
    if not t:
        raise HTTPException(status_code=404, detail="Threat record not found")
    return _serialize_threat(t, include_indicators=True)


@router.get("/threat-reports", response_model=PaginatedResponse[ThreatReportOut])
def list_user_reports(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles = set(get_user_roles(current_user))
    query = db.query(ThreatReport)
    if "admin" not in roles and "analyst" not in roles:
        query = query.filter(ThreatReport.submitted_by == current_user.id)
    if status_filter:
        query = query.filter(ThreatReport.report_status == status_filter)

    total = query.count()
    rows = (
        query.order_by(ThreatReport.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(
        items=[_serialize_report(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/threat-reports", response_model=ThreatReportOut, status_code=status.HTTP_201_CREATED)
def create_threat_report(
    payload: ThreatReportCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = ThreatReport(
        submitted_by=current_user.id,
        threat_type=payload.threat_type.strip(),
        target_indicator=payload.target_indicator.strip(),
        description=payload.description.strip(),
        evidence_reference=payload.evidence_reference.strip() if payload.evidence_reference else None,
        report_status="pending",
    )
    db.add(report)
    db.flush()

    enqueue_outbox_event(
        db,
        worksheet="Threat Reports",
        record_id=str(report.id),
        operation="UPSERT",
        row_payload={
            "Report ID": str(report.id),
            "Submitted By": str(report.submitted_by),
            "Threat Type": report.threat_type,
            "Description": report.description,
            "Evidence Reference": report.evidence_reference or "",
            "Report Status": report.report_status,
            "Reviewed By": "",
            "Submission Date": report.created_at.isoformat(),
        },
        source_version=report.row_version,
    )
    record_audit(
        db,
        user_id=current_user.id,
        action="THREAT_REPORT_SUBMITTED",
        resource="threat_reports",
        resource_id=str(report.id),
        ip_address=get_client_ip(request),
        details={"threat_type": report.threat_type, "indicator": report.target_indicator},
    )
    db.commit()
    db.refresh(report)
    background_tasks.add_task(_bg_flush_excel)
    return _serialize_report(report)
