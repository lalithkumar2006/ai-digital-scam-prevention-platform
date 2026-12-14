from datetime import datetime, timedelta, timezone
from typing import Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_roles
from app.db.session import get_db
from app.models.entities import (
    ExcelSyncLog,
    Notification,
    Scan,
    Threat,
    ThreatReport,
    User,
)
from app.schemas.schemas import DashboardAnalyticsOut, TrendPointOut
from app.services.scan_service import serialize_scan_report
from excel_integration.sync_engine import get_excel_status_summary

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardAnalyticsOut)
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles = set(get_user_roles(current_user))
    is_privileged = "admin" in roles or "analyst" in roles

    scan_query = db.query(Scan)
    if not is_privileged:
        scan_query = scan_query.filter(Scan.user_id == current_user.id)

    all_scans = scan_query.order_by(Scan.created_at.desc()).all()
    total_scans = len(all_scans)
    safe_scans = sum(1 for s in all_scans if s.classification == "Safe")
    susp_scans = sum(1 for s in all_scans if s.classification == "Suspicious")
    mal_scans = sum(1 for s in all_scans if s.classification == "Malicious")
    avg_risk = (sum(float(s.risk_score) for s in all_scans) / total_scans) if total_scans else 0.0

    cat_counts: Dict[str, int] = {}
    for s in all_scans:
        cat_counts[s.scan_type] = cat_counts.get(s.scan_type, 0) + 1

    total_users = db.query(func.count(User.id)).scalar() or 0
    total_reports = db.query(func.count(ThreatReport.id)).scalar() or 0
    verified_threats = (
        db.query(func.count(Threat.id))
        .filter(Threat.verification_status == "verified")
        .scalar()
        or 0
    )
    unread_notifs = (
        db.query(func.count(Notification.id))
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .scalar()
        or 0
    )

    excel_summary = get_excel_status_summary(db)
    last_sync = (
        db.query(ExcelSyncLog)
        .filter(ExcelSyncLog.sync_status == "SUCCESS")
        .order_by(ExcelSyncLog.synced_at.desc())
        .first()
    )

    return DashboardAnalyticsOut(
        total_users=total_users,
        total_scans=total_scans,
        safe_scans=safe_scans,
        suspicious_scans=susp_scans,
        malicious_scans=mal_scans,
        total_threat_reports=total_reports,
        verified_threats=verified_threats,
        unread_notifications=unread_notifs,
        average_risk_score=round(avg_risk, 2),
        excel_sync_status=excel_summary["connection_status"],
        last_excel_sync=last_sync.synced_at if last_sync else None,
        scans_by_category=[{"category": k, "count": v} for k, v in sorted(cat_counts.items())],
        recent_scans=[serialize_scan_report(s, s.result) for s in all_scans[:8]],
    )


@router.get("/trends")
def get_scan_trends(
    days: int = Query(default=14, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles = set(get_user_roles(current_user))
    is_privileged = "admin" in roles or "analyst" in roles

    start_dt = datetime.now(timezone.utc) - timedelta(days=days - 1)
    query = db.query(Scan).filter(Scan.created_at >= start_dt)
    if not is_privileged:
        query = query.filter(Scan.user_id == current_user.id)
    scans = query.all()

    buckets: Dict[str, Dict[str, int]] = {}
    for offset in range(days):
        day_str = (start_dt + timedelta(days=offset)).strftime("%Y-%m-%d")
        buckets[day_str] = {"safe": 0, "suspicious": 0, "malicious": 0, "total": 0}

    for s in scans:
        key = s.created_at.strftime("%Y-%m-%d")
        if key not in buckets:
            buckets[key] = {"safe": 0, "suspicious": 0, "malicious": 0, "total": 0}
        buckets[key]["total"] += 1
        if s.classification == "Safe":
            buckets[key]["safe"] += 1
        elif s.classification == "Suspicious":
            buckets[key]["suspicious"] += 1
        else:
            buckets[key]["malicious"] += 1

    points = [
        TrendPointOut(
            date=day,
            safe=vals["safe"],
            suspicious=vals["suspicious"],
            malicious=vals["malicious"],
            total=vals["total"],
        )
        for day, vals in sorted(buckets.items())
    ]
    return {"points": points}
