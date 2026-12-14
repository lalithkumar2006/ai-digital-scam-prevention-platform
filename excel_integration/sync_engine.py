from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    ExcelSyncConflict,
    ExcelSyncLog,
    ExcelSyncOutbox,
    Notification,
    SystemSetting,
    Threat,
    ThreatReport,
    User,
)
from app.services.audit_service import record_audit
from excel_integration.graph_client import graph_client
from excel_integration.schema_rules import (
    FORBIDDEN_IMPORT_FIELDS,
    WORKSHEET_SCHEMAS,
    get_editable_columns,
)
from excel_integration.workbook_builder import (
    build_workbook,
    read_sync_metadata,
    read_workbook_sheet,
)


def get_local_workbook_path() -> Path:
    settings = get_settings()
    return Path(settings.EXCEL_LOCAL_EXPORT_DIR) / "Digital_Scam_Prevention_Database.xlsx"


def generate_and_optionally_upload_workbook(db: Session, *, upload_if_connected: bool = True) -> Path:
    wb_path = get_local_workbook_path()
    build_workbook(db, wb_path)

    if upload_if_connected and graph_client.get_valid_access_token(db):
        graph_client.upload_workbook(db, wb_path)

    return wb_path


def process_outbox_events(db: Session, *, batch_size: int = 100) -> int:
    """Drain pending PostgreSQL->Excel outbox events asynchronously and idempotently."""
    now = datetime.now(timezone.utc)
    pending = (
        db.query(ExcelSyncOutbox)
        .filter(
            ExcelSyncOutbox.status == "PENDING",
            (ExcelSyncOutbox.next_retry_at.is_(None)) | (ExcelSyncOutbox.next_retry_at <= now),
        )
        .order_by(ExcelSyncOutbox.created_at.asc())
        .limit(batch_size)
        .all()
    )
    if not pending:
        return 0

    try:
        generate_and_optionally_upload_workbook(db, upload_if_connected=True)
        for item in pending:
            item.status = "PROCESSED"
            item.processed_at = datetime.now(timezone.utc)
            db.add(
                ExcelSyncLog(
                    direction="PG_TO_EXCEL",
                    worksheet=item.worksheet,
                    record_id=item.record_id,
                    sync_status="SUCCESS",
                    attempt_count=item.retry_count + 1,
                    payload_snapshot=item.row_payload,
                )
            )
        db.commit()
        return len(pending)
    except Exception as exc:
        for item in pending:
            item.retry_count += 1
            if item.retry_count >= 5:
                item.status = "FAILED"
            backoff = min(600, 15 * (2 ** (item.retry_count - 1)))
            item.next_retry_at = now + timedelta(seconds=backoff)
            item.last_error = str(exc)[:400]
            db.add(
                ExcelSyncLog(
                    direction="PG_TO_EXCEL",
                    worksheet=item.worksheet,
                    record_id=item.record_id,
                    sync_status="FAILED",
                    attempt_count=item.retry_count,
                    error_details=str(exc)[:400],
                    payload_snapshot=item.row_payload,
                )
            )
        db.commit()
        return 0


def _authorize_editor(actor: Optional[User], allowed_roles: set[str]) -> bool:
    if actor is None:
        return False
    user_roles = {ur.role.name for ur in actor.user_roles if ur.role}
    return bool(user_roles.intersection(allowed_roles))


def apply_inbound_excel_edit(
    db: Session,
    *,
    worksheet: str,
    record_id: str,
    changes: Dict[str, Any],
    expected_version: Optional[int] = None,
    actor: Optional[User] = None,
    ip_address: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Validate and apply a single inbound Excel row edit to PostgreSQL.
    Returns (sync_status, message) where sync_status in {'SUCCESS', 'CONFLICT', 'REJECTED'}.
    """
    schema = WORKSHEET_SCHEMAS.get(worksheet)
    if not schema:
        _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", "Unknown worksheet", changes)
        db.commit()
        return "REJECTED", f"Unsupported worksheet '{worksheet}'"

    editable_cols = get_editable_columns(worksheet)
    if not editable_cols:
        _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", "Worksheet is read-only", changes)
        db.commit()
        return "REJECTED", f"Worksheet '{worksheet}' is read-only and cannot modify PostgreSQL"

    allowed_roles: set[str] = set(schema["allowed_roles"])  # type: ignore[arg-type]
    if not _authorize_editor(actor, allowed_roles):
        _log_sync(
            db,
            "EXCEL_TO_PG",
            worksheet,
            record_id,
            "REJECTED",
            "Unauthorized Excel editor role",
            changes,
        )
        db.commit()
        return "REJECTED", "User is not authorized to apply Excel edits to this worksheet"

    # Reject forbidden columns, PK edits, or non-editable fields
    pk_name = str(schema["pk"])
    for field in changes:
        lowered = field.lower()
        if lowered in FORBIDDEN_IMPORT_FIELDS or field == pk_name or field not in editable_cols:
            reason = f"Field '{field}' is protected/read-only and cannot be modified from Excel"
            _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", reason, changes)
            record_audit(
                db,
                user_id=actor.id if actor else None,
                action="EXCEL_INBOUND_REJECTED",
                resource=worksheet,
                resource_id=record_id,
                action_status="REJECTED",
                ip_address=ip_address,
                details={"field": field, "reason": reason},
                enqueue_excel=False,
            )
            db.commit()
            return "REJECTED", reason

    validators: Dict[str, set[str]] = schema["validators"]  # type: ignore[assignment]
    for field, val in changes.items():
        allowed_vals = validators.get(field)
        if allowed_vals is not None and str(val) not in allowed_vals:
            reason = f"Invalid value '{val}' for '{field}'. Allowed: {sorted(allowed_vals)}"
            _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", reason, changes)
            db.commit()
            return "REJECTED", reason

    try:
        rec_uuid = uuid.UUID(record_id)
    except ValueError:
        _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", "Invalid immutable primary key UUID", changes)
        db.commit()
        return "REJECTED", "Invalid primary key format"

    # Dispatch per worksheet inside transaction
    if worksheet == "Users":
        obj = db.query(User).filter(User.id == rec_uuid).first()
        if not obj:
            _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", "User record not found", changes)
            db.commit()
            return "REJECTED", "Record not found"
        if expected_version is not None and obj.row_version != expected_version:
            return _record_conflict(
                db, worksheet, record_id, "Account Status",
                {"Account Status": obj.account_status}, changes, obj.row_version, expected_version
            )
        obj.account_status = str(changes["Account Status"])
        obj.row_version += 1

    elif worksheet == "Threat Intelligence":
        obj_t = db.query(Threat).filter(Threat.id == rec_uuid).first()
        if not obj_t:
            _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", "Threat record not found", changes)
            db.commit()
            return "REJECTED", "Record not found"
        if expected_version is not None and obj_t.row_version != expected_version:
            return _record_conflict(
                db, worksheet, record_id, ",".join(changes.keys()),
                {
                    "Threat Category": obj_t.threat_category,
                    "Reputation": obj_t.reputation,
                    "Verification Status": obj_t.verification_status,
                },
                changes, obj_t.row_version, expected_version,
            )
        if "Threat Category" in changes:
            obj_t.threat_category = str(changes["Threat Category"])
        if "Reputation" in changes:
            obj_t.reputation = str(changes["Reputation"])
        if "Verification Status" in changes:
            obj_t.verification_status = str(changes["Verification Status"])
        obj_t.row_version += 1

    elif worksheet == "Threat Reports":
        obj_r = db.query(ThreatReport).filter(ThreatReport.id == rec_uuid).first()
        if not obj_r:
            _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", "Report record not found", changes)
            db.commit()
            return "REJECTED", "Record not found"
        if expected_version is not None and obj_r.row_version != expected_version:
            return _record_conflict(
                db, worksheet, record_id, "Report Status",
                {"Report Status": obj_r.report_status}, changes, obj_r.row_version, expected_version,
            )
        obj_r.report_status = str(changes["Report Status"])
        if actor:
            obj_r.reviewed_by = actor.id
        obj_r.row_version += 1

    elif worksheet == "Notifications":
        obj_n = db.query(Notification).filter(Notification.id == rec_uuid).first()
        if not obj_n:
            _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", "Notification not found", changes)
            db.commit()
            return "REJECTED", "Record not found"
        if actor and obj_n.user_id != actor.id and not _authorize_editor(actor, {"admin"}):
            _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "REJECTED", "Cannot update another user's notification", changes)
            db.commit()
            return "REJECTED", "Forbidden notification edit"
        obj_n.is_read = str(changes["Read Status"]) == "Read"

    sync_log = _log_sync(db, "EXCEL_TO_PG", worksheet, record_id, "SUCCESS", None, changes)
    record_audit(
        db,
        user_id=actor.id if actor else None,
        action="EXCEL_TO_PG_SYNC",
        resource=worksheet,
        resource_id=record_id,
        action_status="SUCCESS",
        ip_address=ip_address,
        details={"changes": changes, "sync_log_id": str(sync_log.id)},
        enqueue_excel=False,
    )
    db.commit()
    return "SUCCESS", f"Synchronized Excel edit to PostgreSQL ({worksheet} / {record_id})"


def reconcile_workbook_inbound(
    db: Session,
    *,
    workbook_path: Optional[Path] = None,
    actor: Optional[User] = None,
) -> Tuple[int, int]:
    """
    Compare editable fields in an updated workbook against baseline _SyncMeta snapshots
    and push valid edits back to PostgreSQL, detecting version conflicts safely.
    Returns (applied_count, conflict_count).
    """
    path = workbook_path or get_local_workbook_path()
    if graph_client.get_valid_access_token(db) and workbook_path is None:
        graph_client.download_cloud_workbook(db, path)

    if not path.exists():
        return 0, 0

    meta = read_sync_metadata(path)
    applied = 0
    conflicts = 0

    for sheet_name in ("Users", "Threat Intelligence", "Threat Reports", "Notifications"):
        schema = WORKSHEET_SCHEMAS[sheet_name]
        pk_col = str(schema["pk"])
        editable = get_editable_columns(sheet_name)
        rows = read_workbook_sheet(path, sheet_name)
        for row in rows:
            rec_id = str(row.get(pk_col) or "").strip()
            if not rec_id:
                continue
            baseline = meta.get(f"{sheet_name}::{rec_id}")
            if not baseline:
                continue
            diff: Dict[str, Any] = {}
            for col in editable:
                new_val = str(row.get(col) if row.get(col) is not None else "")
                old_val = str(baseline.get(col, ""))
                if new_val != old_val:
                    diff[col] = new_val
            if diff:
                status_val, _ = apply_inbound_excel_edit(
                    db,
                    worksheet=sheet_name,
                    record_id=rec_id,
                    changes=diff,
                    expected_version=int(baseline.get("version", 1)),
                    actor=actor,
                )
                if status_val == "SUCCESS":
                    applied += 1
                elif status_val == "CONFLICT":
                    conflicts += 1

    # Refresh workbook baseline after reconciliation if edits occurred
    if applied > 0:
        build_workbook(db, path)

    return applied, conflicts


def resolve_conflict_record(
    db: Session,
    *,
    conflict_id: uuid.UUID,
    strategy: str,
    admin_user: User,
    note: Optional[str] = None,
) -> ExcelSyncConflict:
    conflict = db.query(ExcelSyncConflict).filter(ExcelSyncConflict.id == conflict_id).first()
    if not conflict:
        raise ValueError("Conflict record not found")
    if conflict.resolution_status != "OPEN":
        raise ValueError("Conflict is already resolved")

    if strategy == "apply_excel":
        apply_inbound_excel_edit(
            db,
            worksheet=conflict.worksheet,
            record_id=conflict.record_id,
            changes=conflict.excel_snapshot,
            expected_version=None,
            actor=admin_user,
        )
        conflict.resolution_status = "RESOLVED_EXCEL"
    else:
        conflict.resolution_status = "RESOLVED_POSTGRES"

    conflict.resolved_by = admin_user.id
    conflict.resolution_note = note or f"Resolved using {strategy}"
    conflict.resolved_at = datetime.now(timezone.utc)

    record_audit(
        db,
        user_id=admin_user.id,
        action="EXCEL_CONFLICT_RESOLVED",
        resource=conflict.worksheet,
        resource_id=conflict.record_id,
        action_status="SUCCESS",
        details={"strategy": strategy, "conflict_id": str(conflict.id)},
    )
    db.commit()
    generate_and_optionally_upload_workbook(db, upload_if_connected=True)
    db.refresh(conflict)
    return conflict


def _record_conflict(
    db: Session,
    worksheet: str,
    record_id: str,
    field_name: str,
    pg_snapshot: Dict[str, Any],
    excel_snapshot: Dict[str, Any],
    pg_version: int,
    excel_version: int,
) -> Tuple[str, str]:
    log_row = _log_sync(
        db,
        "EXCEL_TO_PG",
        worksheet,
        record_id,
        "CONFLICT",
        f"Version mismatch: PostgreSQL v{pg_version} != Excel v{excel_version}",
        excel_snapshot,
    )
    db.flush()
    db.add(
        ExcelSyncConflict(
            sync_log_id=log_row.id,
            worksheet=worksheet,
            record_id=record_id,
            field_name=field_name,
            pg_snapshot=pg_snapshot,
            excel_snapshot=excel_snapshot,
            pg_version=pg_version,
            excel_version=excel_version,
            resolution_status="OPEN",
        )
    )
    db.commit()
    return "CONFLICT", f"Version conflict logged for {worksheet} ({record_id})"


def _log_sync(
    db: Session,
    direction: str,
    worksheet: str,
    record_id: str,
    sync_status: str,
    error_details: Optional[str],
    payload: Dict[str, Any],
) -> ExcelSyncLog:
    row = ExcelSyncLog(
        direction=direction,
        worksheet=worksheet,
        record_id=record_id,
        sync_status=sync_status,
        attempt_count=1,
        error_details=error_details,
        payload_snapshot=payload,
    )
    db.add(row)
    return row


def get_excel_status_summary(db: Session) -> Dict[str, Any]:
    settings = get_settings()
    wb_path = get_local_workbook_path()
    oauth_configured = graph_client.is_oauth_configured()
    has_token = bool(graph_client.get_valid_access_token(db))

    web_url_row = db.query(SystemSetting).filter(SystemSetting.setting_key == "ms_graph_web_url").first()
    cloud_web_url = web_url_row.setting_value if web_url_row and web_url_row.setting_value else None

    last_ok = (
        db.query(ExcelSyncLog)
        .filter(ExcelSyncLog.sync_status == "SUCCESS")
        .order_by(ExcelSyncLog.synced_at.desc())
        .first()
    )
    last_err = (
        db.query(ExcelSyncLog)
        .filter(ExcelSyncLog.sync_status.in_(["FAILED", "REJECTED", "CONFLICT"]))
        .order_by(ExcelSyncLog.synced_at.desc())
        .first()
    )
    total_synced = db.query(ExcelSyncLog).filter(ExcelSyncLog.sync_status == "SUCCESS").count()
    pending_outbox = db.query(ExcelSyncOutbox).filter(ExcelSyncOutbox.status == "PENDING").count()
    open_conflicts = db.query(ExcelSyncConflict).filter(ExcelSyncConflict.resolution_status == "OPEN").count()

    if has_token:
        conn_status = "CONNECTED"
        note = (
            "Connected to Microsoft OneDrive/SharePoint via Microsoft Graph OAuth. "
            "PostgreSQL changes sync automatically via outbox worker, and cloud workbook edits sync via webhooks/delta reconciliation."
        )
    elif oauth_configured:
        conn_status = "OAUTH_REQUIRED"
        note = (
            "Microsoft App credentials are configured, but an authorized account session is not yet connected. "
            "Click 'Connect Excel Account' to authorize OneDrive/SharePoint access. Locally downloaded .xlsx files are static exports."
        )
    else:
        conn_status = "LOCAL_STAGING"
        note = (
            "Microsoft Graph OAuth credentials (MICROSOFT_CLIENT_ID / MICROSOFT_CLIENT_SECRET) are not configured. "
            "PostgreSQL changes still synchronize to the local formatted workbook for download/testing, while automatic bidirectional cloud sync requires connecting OneDrive or SharePoint."
        )

    return {
        "workbook_name": "Digital_Scam_Prevention_Database.xlsx",
        "cloud_storage_location": settings.MICROSOFT_ONEDRIVE_FOLDER_PATH,
        "connection_status": conn_status,
        "cloud_web_url": cloud_web_url,
        "last_successful_sync": last_ok.synced_at if last_ok else None,
        "last_sync_error": last_err.error_details if last_err else None,
        "total_synchronized_records": total_synced,
        "pending_sync_tasks": pending_outbox,
        "unresolved_conflicts": open_conflicts,
        "oauth_configured": oauth_configured,
        "local_workbook_exists": wb_path.exists(),
        "note": note,
    }
