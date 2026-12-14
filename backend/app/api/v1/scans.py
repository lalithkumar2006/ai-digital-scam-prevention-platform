from typing import Optional
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user, get_user_roles
from app.db.session import SessionLocal, get_db
from app.models.entities import Scan, User
from app.schemas.schemas import (
    EmailScanRequest,
    InvestmentScanRequest,
    JobScanRequest,
    MessageScanRequest,
    PaginatedResponse,
    PhoneScanRequest,
    ScanReportOut,
    ShoppingScanRequest,
    UrlScanRequest,
)
from app.services.risk_engine import decode_qr_image_bytes
from app.services.scan_service import execute_scan, extract_all_urls, serialize_scan_report
from excel_integration.sync_engine import process_outbox_events

router = APIRouter(prefix="/scans", tags=["Scam Scans"])


def _bg_flush_excel() -> None:
    with SessionLocal() as bg_db:
        process_outbox_events(bg_db)


@router.post("/url", response_model=ScanReportOut)
def scan_url(
    payload: UrlScanRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = execute_scan(
        db,
        user=current_user,
        category="url",
        raw_input=payload.url,
        ml_domain="url",
        ml_text=payload.url,
        urls=[payload.url],
        payload_meta={"url": payload.url, "context": payload.context},
        ip_address=get_client_ip(request),
    )
    background_tasks.add_task(_bg_flush_excel)
    return report


@router.post("/message", response_model=ScanReportOut)
def scan_message(
    payload: MessageScanRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    urls = extract_all_urls(payload.message)
    extra = [payload.sender] if payload.sender else []
    report = execute_scan(
        db,
        user=current_user,
        category="sms",
        raw_input=payload.message,
        ml_domain="sms",
        ml_text=payload.message,
        urls=urls,
        payload_meta={"message": payload.message, "sender": payload.sender},
        ip_address=get_client_ip(request),
        extra_indicators=extra,
    )
    background_tasks.add_task(_bg_flush_excel)
    return report


@router.post("/email", response_model=ScanReportOut)
def scan_email(
    payload: EmailScanRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    combined = f"Subject: {payload.subject}\nSender: {payload.sender_email}\n{payload.body}"
    urls = extract_all_urls(payload.body, payload.subject)
    report = execute_scan(
        db,
        user=current_user,
        category="email",
        raw_input=combined,
        ml_domain="email",
        ml_text=combined,
        urls=urls,
        payload_meta=payload.model_dump(),
        ip_address=get_client_ip(request),
        extra_indicators=[payload.sender_email],
    )
    background_tasks.add_task(_bg_flush_excel)
    return report


@router.post("/job", response_model=ScanReportOut)
def scan_job(
    payload: JobScanRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    combined = (
        f"{payload.job_title} at {payload.company_name}. "
        f"Salary: {payload.salary_offered or 'unspecified'}. "
        f"Recruiter: {payload.recruiter_email or 'unspecified'}. {payload.description}"
    )
    if payload.requests_payment:
        combined += " Requests upfront security fee deposit payment."
    urls = extract_all_urls(payload.description)
    extra = [payload.recruiter_email] if payload.recruiter_email else []
    report = execute_scan(
        db,
        user=current_user,
        category="job",
        raw_input=combined,
        ml_domain="job",
        ml_text=combined,
        urls=urls,
        payload_meta=payload.model_dump(),
        ip_address=get_client_ip(request),
        extra_indicators=extra,
    )
    background_tasks.add_task(_bg_flush_excel)
    return report


@router.post("/investment", response_model=ScanReportOut)
def scan_investment(
    payload: InvestmentScanRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    combined = (
        f"Platform: {payload.platform_name}. Promised return: {payload.promised_return}. "
        f"Channel: {payload.contact_channel or 'unspecified'}. {payload.pitch_text}"
    )
    urls = extract_all_urls(payload.url or "", payload.pitch_text)
    report = execute_scan(
        db,
        user=current_user,
        category="investment",
        raw_input=combined,
        ml_domain="investment",
        ml_text=combined,
        urls=urls,
        payload_meta=payload.model_dump(),
        ip_address=get_client_ip(request),
    )
    background_tasks.add_task(_bg_flush_excel)
    return report


@router.post("/phone", response_model=ScanReportOut)
def scan_phone(
    payload: PhoneScanRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw = f"{payload.phone_number} ({payload.country_code or 'unknown'}) — {payload.context or ''}".strip()
    report = execute_scan(
        db,
        user=current_user,
        category="phone",
        raw_input=raw,
        ml_domain="sms",
        ml_text=payload.context or payload.phone_number,
        urls=extract_all_urls(payload.context or ""),
        payload_meta=payload.model_dump(),
        ip_address=get_client_ip(request),
        extra_indicators=[payload.phone_number],
    )
    background_tasks.add_task(_bg_flush_excel)
    return report


@router.post("/shopping", response_model=ScanReportOut)
def scan_shopping(
    payload: ShoppingScanRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw = (
        f"Store: {payload.store_name} | URL: {payload.store_url or 'N/A'} | "
        f"Price: {payload.listed_price or 'N/A'} | Payment: {payload.payment_methods or 'N/A'} | "
        f"{payload.product_description}"
    )
    urls = extract_all_urls(payload.store_url or "", payload.product_description)
    report = execute_scan(
        db,
        user=current_user,
        category="shopping",
        raw_input=raw,
        ml_domain="url",
        ml_text=raw,
        urls=urls,
        payload_meta=payload.model_dump(),
        ip_address=get_client_ip(request),
    )
    background_tasks.add_task(_bg_flush_excel)
    return report


@router.post("/qr", response_model=ScanReportOut)
async def scan_qr(
    request: Request,
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(default=None),
    payload_text: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    decoded_payload = payload_text.strip() if payload_text else ""
    if file is not None:
        raw_bytes = await file.read()
        decoded_img = decode_qr_image_bytes(raw_bytes)
        if not decoded_img and not decoded_payload:
            raise HTTPException(
                status_code=400,
                detail="Could not decode a valid QR code from the uploaded image",
            )
        if decoded_img:
            decoded_payload = decoded_img

    if not decoded_payload:
        raise HTTPException(status_code=400, detail="Provide a QR code image or payload text")

    urls = extract_all_urls(decoded_payload)
    if not urls and "." in decoded_payload and " " not in decoded_payload and "://" not in decoded_payload:
        urls = [f"https://{decoded_payload}"]

    ml_domain = "url" if urls else "sms"
    report = execute_scan(
        db,
        user=current_user,
        category="qr",
        raw_input=decoded_payload,
        ml_domain=ml_domain,
        ml_text=decoded_payload,
        urls=urls,
        payload_meta={"decoded_payload": decoded_payload},
        ip_address=get_client_ip(request),
        extra_indicators=[decoded_payload],
    )
    background_tasks.add_task(_bg_flush_excel)
    return report


@router.get("/history", response_model=PaginatedResponse[ScanReportOut])
def get_scan_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    scan_type: Optional[str] = None,
    classification: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles = set(get_user_roles(current_user))
    query = db.query(Scan)
    if "admin" not in roles and "analyst" not in roles:
        query = query.filter(Scan.user_id == current_user.id)

    if scan_type:
        query = query.filter(Scan.scan_type == scan_type)
    if classification:
        query = query.filter(Scan.classification == classification)
    if search:
        like_term = f"%{search.strip()}%"
        query = query.filter(Scan.masked_input.ilike(like_term))

    total = query.count()
    rows = (
        query.order_by(Scan.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = [serialize_scan_report(s, s.result) for s in rows]
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{scan_id}", response_model=ScanReportOut)
def get_scan_detail(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        scan_uuid = uuid.UUID(scan_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid scan ID") from exc

    scan = db.query(Scan).filter(Scan.id == scan_uuid).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan record not found")

    roles = set(get_user_roles(current_user))
    if scan.user_id != current_user.id and "admin" not in roles and "analyst" not in roles:
        raise HTTPException(status_code=403, detail="Not authorized to access this scan")

    return serialize_scan_report(scan, scan.result)
