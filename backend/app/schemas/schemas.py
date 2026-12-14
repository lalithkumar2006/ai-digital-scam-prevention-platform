from datetime import datetime
from typing import Any, Dict, Generic, List, Literal, Optional, TypeVar
from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int


# ---------------- Auth & Users ---------------- #
class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    current_password: Optional[str] = None
    new_password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: str
    account_status: str
    is_verified: bool
    roles: List[str]
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None


class AuthTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


# ---------------- Scans & Reports ---------------- #
class UrlScanRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
    context: Optional[str] = Field(default=None, max_length=500)


class MessageScanRequest(BaseModel):
    message: str = Field(min_length=3, max_length=4000)
    sender: Optional[str] = Field(default=None, max_length=120)


class EmailScanRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=300)
    sender_email: EmailStr
    body: str = Field(min_length=5, max_length=15000)
    headers: Optional[str] = Field(default=None, max_length=5000)


class JobScanRequest(BaseModel):
    job_title: str = Field(min_length=2, max_length=200)
    company_name: str = Field(min_length=2, max_length=200)
    recruiter_email: Optional[str] = Field(default=None, max_length=255)
    salary_offered: Optional[str] = Field(default=None, max_length=120)
    description: str = Field(min_length=10, max_length=10000)
    requests_payment: bool = False


class InvestmentScanRequest(BaseModel):
    platform_name: str = Field(min_length=2, max_length=200)
    promised_return: str = Field(min_length=2, max_length=200)
    pitch_text: str = Field(min_length=5, max_length=10000)
    contact_channel: Optional[str] = Field(default=None, max_length=120)
    url: Optional[str] = Field(default=None, max_length=1024)


class PhoneScanRequest(BaseModel):
    phone_number: str = Field(min_length=5, max_length=35)
    country_code: Optional[str] = Field(default=None, max_length=10)
    context: Optional[str] = Field(default=None, max_length=500)


class ShoppingScanRequest(BaseModel):
    store_name: str = Field(min_length=2, max_length=200)
    store_url: Optional[str] = Field(default=None, max_length=1024)
    product_description: str = Field(min_length=5, max_length=6000)
    listed_price: Optional[str] = Field(default=None, max_length=100)
    payment_methods: Optional[str] = Field(default=None, max_length=250)


class ExternalIntelFinding(BaseModel):
    provider: str
    status: Literal["CLEAN", "DETECTED", "SUSPICIOUS", "UNAVAILABLE", "RATE_LIMITED", "ERROR"]
    verdict: Optional[str] = None
    confidence: Optional[float] = None
    details: str
    checked_at: datetime


class ExplainabilityFactor(BaseModel):
    feature: str
    impact: float
    direction: Literal["risk_increasing", "risk_decreasing"]
    method: Literal["SHAP", "LIME", "HEURISTIC"]
    description: str


class ScanReportOut(BaseModel):
    scan_id: str
    input_category: str
    submitted_content: str
    classification: Literal["Safe", "Suspicious", "Malicious"]
    risk_score: float
    model_confidence: float
    threat_category: str
    external_intelligence_findings: List[ExternalIntelFinding]
    suspicious_indicators: List[str]
    explainability_factors: List[ExplainabilityFactor]
    ai_explanation: str
    recommended_safety_actions: List[str]
    safety_disclaimer: str
    model_version: str
    scan_timestamp: datetime
    status: str


# ---------------- Threats & Reports ---------------- #
class ThreatIndicatorOut(BaseModel):
    key: str
    value: str
    confidence: float


class ThreatOut(BaseModel):
    id: str
    indicator_type: str
    indicator_value: str
    threat_category: str
    threat_source: str
    reputation: str
    severity_score: float
    verification_status: str
    first_seen: datetime
    last_updated: datetime
    indicators: Optional[List[ThreatIndicatorOut]] = None


class ThreatReportCreate(BaseModel):
    threat_type: str = Field(min_length=2, max_length=64)
    target_indicator: str = Field(min_length=3, max_length=512)
    description: str = Field(min_length=10, max_length=3000)
    evidence_reference: Optional[str] = Field(default=None, max_length=500)


class ThreatReportOut(BaseModel):
    id: str
    submitted_by: str
    submitted_by_email: Optional[str] = None
    threat_type: str
    target_indicator: str
    description: str
    evidence_reference: Optional[str] = None
    report_status: str
    reviewed_by: Optional[str] = None
    reviewer_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


# ---------------- Notifications & Analytics ---------------- #
class NotificationOut(BaseModel):
    id: str
    user_id: str
    notification_type: str
    title: str
    message: str
    is_read: bool
    created_at: datetime


class DashboardAnalyticsOut(BaseModel):
    total_users: int
    total_scans: int
    safe_scans: int
    suspicious_scans: int
    malicious_scans: int
    total_threat_reports: int
    verified_threats: int
    unread_notifications: int
    average_risk_score: float
    excel_sync_status: str
    last_excel_sync: Optional[datetime] = None
    scans_by_category: List[Dict[str, Any]]
    recent_scans: List[ScanReportOut]


class TrendPointOut(BaseModel):
    date: str
    safe: int
    suspicious: int
    malicious: int
    total: int


# ---------------- Admin & Models ---------------- #
class UserStatusUpdate(BaseModel):
    account_status: Literal["active", "suspended", "pending", "locked"]


class UserRoleUpdate(BaseModel):
    role_name: Literal["user", "analyst", "admin"]


class ReportReviewUpdate(BaseModel):
    report_status: Literal["pending", "investigating", "verified", "rejected"]
    reviewer_notes: Optional[str] = Field(default=None, max_length=1000)


class ThreatVerifyUpdate(BaseModel):
    verification_status: Literal["unverified", "verified", "false_positive", "archived"]
    reputation: Optional[Literal["clean", "suspicious", "malicious"]] = None
    threat_category: Optional[str] = Field(default=None, max_length=120)


class ModelEvaluationOut(BaseModel):
    id: str
    domain: str
    model_name: str
    version_tag: str
    is_active: bool
    dataset_name: str
    sample_count: int
    accuracy: float
    precision_score: float
    recall_score: float
    f1_score: float
    roc_auc: float
    pr_auc: float
    confusion_matrix: List[List[int]]
    evaluated_at: datetime


class AuditLogOut(BaseModel):
    id: str
    user_id: Optional[str] = None
    action: str
    resource: str
    resource_id: Optional[str] = None
    action_status: str
    ip_address: Optional[str] = None
    details: Dict[str, Any]
    created_at: datetime


class ApiIntegrationLogOut(BaseModel):
    id: str
    provider: str
    request_type: str
    http_status: Optional[int] = None
    response_status: str
    latency_ms: Optional[int] = None
    error_details: Optional[str] = None
    created_at: datetime


class SystemSettingOut(BaseModel):
    id: str
    setting_key: str
    setting_value: str
    is_secret: bool
    description: Optional[str] = None
    updated_at: datetime


class SystemSettingUpdate(BaseModel):
    setting_key: str
    setting_value: str


# ---------------- Excel Integration ---------------- #
class ExcelStatusOut(BaseModel):
    workbook_name: str
    cloud_storage_location: str
    connection_status: Literal["CONNECTED", "OAUTH_REQUIRED", "LOCAL_STAGING", "ERROR"]
    cloud_web_url: Optional[str] = None
    last_successful_sync: Optional[datetime] = None
    last_sync_error: Optional[str] = None
    total_synchronized_records: int
    pending_sync_tasks: int
    unresolved_conflicts: int
    oauth_configured: bool
    local_workbook_exists: bool
    note: str


class ExcelSyncRequest(BaseModel):
    direction: Literal["bidirectional", "pg_to_excel", "excel_to_pg"] = "bidirectional"


class ExcelSyncLogOut(BaseModel):
    id: str
    direction: str
    worksheet: str
    record_id: str
    sync_status: str
    attempt_count: int
    error_details: Optional[str] = None
    synced_at: datetime


class ExcelConflictOut(BaseModel):
    id: str
    worksheet: str
    record_id: str
    field_name: str
    pg_snapshot: Dict[str, Any]
    excel_snapshot: Dict[str, Any]
    pg_version: int
    excel_version: int
    resolution_status: str
    resolution_note: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None


class ConflictResolutionRequest(BaseModel):
    strategy: Literal["keep_postgres", "apply_excel"]
    note: Optional[str] = Field(default=None, max_length=500)


class ExcelInboundEdit(BaseModel):
    worksheet: str
    record_id: str
    expected_version: Optional[int] = None
    changes: Dict[str, Any]
    editor_email: Optional[str] = None
