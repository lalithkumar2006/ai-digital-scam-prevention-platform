from typing import Optional
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user, require_roles
from app.core.config import get_settings
from app.core.redis_client import cache_backend
from app.db.session import get_db
from app.models.entities import ExcelSyncConflict, ExcelSyncLog, User
from app.schemas.schemas import (
    ConflictResolutionRequest,
    ExcelConflictOut,
    ExcelInboundEdit,
    ExcelStatusOut,
    ExcelSyncLogOut,
    ExcelSyncRequest,
    PaginatedResponse,
)
from app.services.audit_service import record_audit
from excel_integration.graph_client import graph_client
from excel_integration.sync_engine import (
    apply_inbound_excel_edit,
    generate_and_optionally_upload_workbook,
    get_excel_status_summary,
    get_local_workbook_path,
    process_outbox_events,
    reconcile_workbook_inbound,
    resolve_conflict_record,
)

router = APIRouter(prefix="/excel", tags=["Excel Synchronization"])


@router.get("/status", response_model=ExcelStatusOut)
def get_excel_status(
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    return get_excel_status_summary(db)


@router.post("/connect")
def connect_excel_account(
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if not graph_client.is_oauth_configured():
        return {
            "mode": "LOCAL_STAGING",
            "auth_url": None,
            "message": (
                "Microsoft Graph OAuth credentials (MICROSOFT_CLIENT_ID / MICROSOFT_CLIENT_SECRET) are not configured in .env. "
                "Automatic OneDrive/SharePoint bidirectional sync requires an Azure App Registration; meanwhile, local workbook export works."
            ),
        }

    state = secrets.token_urlsafe(24)
    cache_backend.set_str(f"ms_oauth_state:{state}", str(current_user.id), ttl_seconds=600)
    auth_url = graph_client.get_authorization_url(state)
    record_audit(
        db,
        user_id=current_user.id,
        action="EXCEL_OAUTH_INITIATED",
        resource="excel_integration",
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {
        "mode": "OAUTH",
        "auth_url": auth_url,
        "message": "Open the Microsoft OAuth authorization URL to grant OneDrive/SharePoint workbook access.",
    }


@router.get("/oauth/callback")
def excel_oauth_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db),
):
    uid = cache_backend.get_str(f"ms_oauth_state:{state}")
    if not uid:
        raise HTTPException(status_code=400, detail="Invalid or expired Microsoft OAuth state")
    cache_backend.delete(f"ms_oauth_state:{state}")

    try:
        graph_client.exchange_code_for_token(db, code)
        generate_and_optionally_upload_workbook(db, upload_if_connected=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"OAuth authorization failed: {exc}") from exc

    return {
        "status": "connected",
        "message": "Microsoft OneDrive/SharePoint connected and initial workbook uploaded.",
    }


@router.post("/generate")
def generate_workbook(
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    wb_path = generate_and_optionally_upload_workbook(db, upload_if_connected=True)
    db.add(
        ExcelSyncLog(
            direction="PG_TO_EXCEL",
            worksheet="ALL",
            record_id="WORKBOOK",
            sync_status="SUCCESS",
            payload_snapshot={"path": str(wb_path)},
        )
    )
    record_audit(
        db,
        user_id=current_user.id,
        action="EXCEL_WORKBOOK_GENERATED",
        resource="excel_integration",
        ip_address=get_client_ip(request),
        enqueue_excel=False,
    )
    db.commit()
    return {
        "status": "generated",
        "workbook_path": str(wb_path),
        "message": "Generated formatted 11-sheet Digital_Scam_Prevention_Database.xlsx from live PostgreSQL queries.",
    }


@router.post("/rebuild")
def rebuild_workbook(
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    wb_path = generate_and_optionally_upload_workbook(db, upload_if_connected=True)
    processed = process_outbox_events(db)
    db.add(
        ExcelSyncLog(
            direction="REBUILD",
            worksheet="ALL",
            record_id="FULL_REBUILD",
            sync_status="SUCCESS",
            payload_snapshot={"path": str(wb_path), "drained_outbox": processed},
        )
    )
    record_audit(
        db,
        user_id=current_user.id,
        action="EXCEL_WORKBOOK_REBUILT",
        resource="excel_integration",
        ip_address=get_client_ip(request),
        enqueue_excel=False,
    )
    db.commit()
    return {
        "status": "rebuilt",
        "synced_records": processed,
        "message": "Full workbook regenerated from authoritative PostgreSQL tables.",
    }


@router.get("/download")
def download_workbook(
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    wb_path = get_local_workbook_path()
    if not wb_path.exists():
        wb_path = generate_and_optionally_upload_workbook(db, upload_if_connected=False)
    else:
        # Refresh before download so exported workbook reflects authoritative PostgreSQL data
        wb_path = generate_and_optionally_upload_workbook(db, upload_if_connected=False)

    return FileResponse(
        path=str(wb_path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="Digital_Scam_Prevention_Database.xlsx",
    )


@router.post("/sync")
def trigger_manual_sync(
    payload: ExcelSyncRequest,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    processed = 0
    conflicts = 0

    if payload.direction in ("bidirectional", "excel_to_pg"):
        applied, c_count = reconcile_workbook_inbound(db, actor=current_user)
        processed += applied
        conflicts += c_count

    if payload.direction in ("bidirectional", "pg_to_excel"):
        processed += process_outbox_events(db)

    record_audit(
        db,
        user_id=current_user.id,
        action="EXCEL_MANUAL_SYNC",
        resource="excel_integration",
        ip_address=get_client_ip(request),
        details={"direction": payload.direction, "processed": processed, "conflicts": conflicts},
        enqueue_excel=False,
    )
    db.commit()

    return {
        "status": "completed",
        "processed": processed,
        "conflicts": conflicts,
        "message": f"Synchronization ({payload.direction}) completed.",
    }


@router.post("/inbound-edit")
def apply_excel_inbound_edit(
    payload: ExcelInboundEdit,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sync_status, message = apply_inbound_excel_edit(
        db,
        worksheet=payload.worksheet,
        record_id=payload.record_id,
        changes=payload.changes,
        expected_version=payload.expected_version,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    if sync_status == "REJECTED":
        raise HTTPException(status_code=400, detail=message)
    return {"sync_status": sync_status, "message": message}


@router.get("/sync-logs", response_model=PaginatedResponse[ExcelSyncLogOut])
def get_sync_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    worksheet: Optional[str] = None,
    direction: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    query = db.query(ExcelSyncLog)
    if worksheet:
        query = query.filter(ExcelSyncLog.worksheet == worksheet)
    if direction:
        query = query.filter(ExcelSyncLog.direction == direction)
    if status:
        query = query.filter(ExcelSyncLog.sync_status == status)

    total = query.count()
    rows = (
        query.order_by(ExcelSyncLog.synced_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(
        items=[
            ExcelSyncLogOut(
                id=str(r.id),
                direction=r.direction,
                worksheet=r.worksheet,
                record_id=r.record_id,
                sync_status=r.sync_status,
                attempt_count=r.attempt_count,
                error_details=r.error_details,
                synced_at=r.synced_at,
            )
            for r in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/conflicts", response_model=PaginatedResponse[ExcelConflictOut])
def get_sync_conflicts(
    status: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    query = db.query(ExcelSyncConflict)
    if status:
        query = query.filter(ExcelSyncConflict.resolution_status == status)
    total = query.count()
    rows = (
        query.order_by(ExcelSyncConflict.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(
        items=[
            ExcelConflictOut(
                id=str(c.id),
                worksheet=c.worksheet,
                record_id=c.record_id,
                field_name=c.field_name,
                pg_snapshot=c.pg_snapshot,
                excel_snapshot=c.excel_snapshot,
                pg_version=c.pg_version,
                excel_version=c.excel_version,
                resolution_status=c.resolution_status,
                resolution_note=c.resolution_note,
                created_at=c.created_at,
                resolved_at=c.resolved_at,
            )
            for c in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/conflicts/{conflict_id}/resolve", response_model=ExcelConflictOut)
def resolve_conflict(
    conflict_id: str,
    payload: ConflictResolutionRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    try:
        c_uuid = uuid.UUID(conflict_id)
        resolved = resolve_conflict_record(
            db,
            conflict_id=c_uuid,
            strategy=payload.strategy,
            admin_user=current_user,
            note=payload.note,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return ExcelConflictOut(
        id=str(resolved.id),
        worksheet=resolved.worksheet,
        record_id=resolved.record_id,
        field_name=resolved.field_name,
        pg_snapshot=resolved.pg_snapshot,
        excel_snapshot=resolved.excel_snapshot,
        pg_version=resolved.pg_version,
        excel_version=resolved.excel_version,
        resolution_status=resolved.resolution_status,
        resolution_note=resolved.resolution_note,
        created_at=resolved.created_at,
        resolved_at=resolved.resolved_at,
    )


@router.post("/webhook")
async def microsoft_graph_webhook(
    request: Request,
    validationToken: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Handle Microsoft Graph subscription validation handshake & change notifications."""
    if validationToken is not None:
        return PlainTextResponse(content=validationToken, status_code=200)

    settings = get_settings()
    body = await request.json()
    notifications = body.get("value", [])
    if not isinstance(notifications, list):
        raise HTTPException(status_code=400, detail="Invalid Graph webhook notification envelope")

    for note in notifications:
        if settings.MICROSOFT_WEBHOOK_SECRET and note.get("clientState") != settings.MICROSOFT_WEBHOOK_SECRET:
            raise HTTPException(status_code=403, detail="Invalid webhook clientState secret")

    changes = graph_client.fetch_delta_changes(db)
    applied, conflicts = reconcile_workbook_inbound(db, actor=None)
    db.add(
        ExcelSyncLog(
            direction="RECONCILE",
            worksheet="ALL",
            record_id="GRAPH_WEBHOOK",
            sync_status="SUCCESS",
            payload_snapshot={"delta_items": len(changes), "applied": applied, "conflicts": conflicts},
        )
    )
    db.commit()
    return Response(status_code=202)
