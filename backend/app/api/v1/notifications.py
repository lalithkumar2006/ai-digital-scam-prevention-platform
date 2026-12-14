import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import SessionLocal, get_db
from app.models.entities import Notification, User
from app.schemas.schemas import NotificationOut, PaginatedResponse
from app.services.audit_service import enqueue_outbox_event
from excel_integration.sync_engine import process_outbox_events

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _bg_flush_excel() -> None:
    with SessionLocal() as bg_db:
        process_outbox_events(bg_db)


def _serialize(n: Notification) -> NotificationOut:
    return NotificationOut(
        id=str(n.id),
        user_id=str(n.user_id),
        notification_type=n.notification_type,
        title=n.title,
        message=n.message,
        is_read=n.is_read,
        created_at=n.created_at,
    )


@router.get("", response_model=PaginatedResponse[NotificationOut])
def list_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    total = query.count()
    rows = (
        query.order_by(Notification.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(
        items=[_serialize(n) for n in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        n_uuid = uuid.UUID(notification_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid notification ID") from exc

    notif = (
        db.query(Notification)
        .filter(Notification.id == n_uuid, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")

    notif.is_read = True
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
            "Read Status": "Read",
            "Created Date": notif.created_at.isoformat(),
        },
    )
    db.commit()
    db.refresh(notif)
    background_tasks.add_task(_bg_flush_excel)
    return _serialize(notif)


@router.post("/read-all")
def mark_all_read(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unread = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .all()
    )
    for n in unread:
        n.is_read = True
    db.commit()
    background_tasks.add_task(_bg_flush_excel)
    return {"updated": len(unread)}
