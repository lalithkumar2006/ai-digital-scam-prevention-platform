from datetime import datetime, timezone
from typing import Any, Dict, Optional
import uuid

from sqlalchemy.orm import Session

from app.models.entities import AuditLog, ExcelSyncOutbox, Notification


def record_audit(
    db: Session,
    *,
    user_id: Optional[uuid.UUID],
    action: str,
    resource: str,
    resource_id: Optional[str] = None,
    action_status: str = "SUCCESS",
    ip_address: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    enqueue_excel: bool = True,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource=resource,
        resource_id=resource_id,
        action_status=action_status,
        ip_address=ip_address,
        details=details or {},
    )
    db.add(entry)
    db.flush()

    if enqueue_excel:
        enqueue_outbox_event(
            db,
            worksheet="Audit Logs",
            record_id=str(entry.id),
            operation="UPSERT",
            row_payload={
                "Audit ID": str(entry.id),
                "User ID": str(entry.user_id) if entry.user_id else "SYSTEM",
                "Action": entry.action,
                "Resource": entry.resource,
                "Action Status": entry.action_status,
                "Timestamp": entry.created_at.isoformat(),
            },
            source_version=1,
        )
    return entry


def create_notification(
    db: Session,
    *,
    user_id: uuid.UUID,
    notification_type: str,
    title: str,
    message: str,
    metadata: Optional[Dict[str, Any]] = None,
    enqueue_excel: bool = True,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        notification_type=notification_type,
        title=title,
        message=message,
        is_read=False,
        metadata_json=metadata or {},
    )
    db.add(notif)
    db.flush()

    if enqueue_excel:
        enqueue_outbox_event(
            db,
            worksheet="Notifications",
            record_id=str(notif.id),
            operation="UPSERT",
            row_payload={
                "Notification ID": str(notif.id),
                "User ID": str(notif.user_id),
                "Notification Type": notif.notification_type,
                "Message": notif.message,
                "Read Status": "Read" if notif.is_read else "Unread",
                "Created Date": notif.created_at.isoformat(),
            },
            source_version=1,
        )
    return notif


def enqueue_outbox_event(
    db: Session,
    *,
    worksheet: str,
    record_id: str,
    operation: str,
    row_payload: Dict[str, Any],
    source_version: int = 1,
) -> ExcelSyncOutbox:
    """Enqueue transactional outbox row inside the same DB transaction."""
    existing_pending = (
        db.query(ExcelSyncOutbox)
        .filter(
            ExcelSyncOutbox.worksheet == worksheet,
            ExcelSyncOutbox.record_id == record_id,
            ExcelSyncOutbox.status == "PENDING",
        )
        .first()
    )
    if existing_pending:
        existing_pending.row_payload = row_payload
        existing_pending.source_version = source_version
        existing_pending.operation = operation
        return existing_pending

    item = ExcelSyncOutbox(
        worksheet=worksheet,
        record_id=record_id,
        operation=operation,
        row_payload=row_payload,
        source_version=source_version,
        status="PENDING",
        created_at=datetime.now(timezone.utc),
    )
    db.add(item)
    return item
