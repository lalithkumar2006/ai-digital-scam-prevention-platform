export type Classification = 'Safe' | 'Suspicious' | 'Malicious';

export type ScanCategory =
  | 'url'
  | 'sms'
  | 'email'
  | 'job'
  | 'investment'
  | 'qr'
  | 'phone'
  | 'shopping';

export interface UserRole {
  name: 'user' | 'analyst' | 'admin' | string;
}

export interface User {
  id: string;
  full_name: string;
  email: string;
  account_status: string;
  is_verified: boolean;
  roles: string[];
  created_at: string;
  updated_at: string;
  last_login_at?: string | null;
}

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface ExternalIntelFinding {
  provider: string;
  status: 'CLEAN' | 'DETECTED' | 'SUSPICIOUS' | 'UNAVAILABLE' | 'RATE_LIMITED' | 'ERROR';
  verdict?: string | null;
  confidence?: number | null;
  details: string;
  checked_at: string;
}

export interface ExplainabilityFactor {
  feature: string;
  impact: number;
  direction: 'risk_increasing' | 'risk_decreasing';
  method: 'SHAP' | 'LIME' | 'HEURISTIC';
  description: string;
}

export interface ScanReport {
  scan_id: string;
  input_category: ScanCategory;
  submitted_content: string;
  classification: Classification;
  risk_score: number;
  model_confidence: number;
  threat_category: string;
  external_intelligence_findings: ExternalIntelFinding[];
  suspicious_indicators: string[];
  explainability_factors: ExplainabilityFactor[];
  ai_explanation: string;
  recommended_safety_actions: string[];
  safety_disclaimer: string;
  model_version: string;
  scan_timestamp: string;
  status: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface ThreatItem {
  id: string;
  indicator_type: string;
  indicator_value: string;
  threat_category: string;
  threat_source: string;
  reputation: string;
  severity_score: number;
  verification_status: string;
  first_seen: string;
  last_updated: string;
  indicators?: Array<{ key: string; value: string; confidence: number }>;
}

export interface ThreatReportItem {
  id: string;
  submitted_by: string;
  submitted_by_email?: string;
  threat_type: string;
  target_indicator: string;
  description: string;
  evidence_reference?: string | null;
  report_status: string;
  reviewed_by?: string | null;
  reviewer_notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface NotificationItem {
  id: string;
  user_id: string;
  notification_type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface ModelEvaluationItem {
  id: string;
  domain: string;
  model_name: string;
  version_tag: string;
  is_active: boolean;
  dataset_name: string;
  sample_count: number;
  accuracy: number;
  precision_score: number;
  recall_score: number;
  f1_score: number;
  roc_auc: number;
  pr_auc: number;
  confusion_matrix: number[][];
  evaluated_at: string;
}

export interface DashboardAnalytics {
  total_users: number;
  total_scans: number;
  safe_scans: number;
  suspicious_scans: number;
  malicious_scans: number;
  total_threat_reports: number;
  verified_threats: number;
  unread_notifications: number;
  average_risk_score: number;
  excel_sync_status: string;
  last_excel_sync?: string | null;
  scans_by_category: Array<{ category: string; count: number }>;
  recent_scans: ScanReport[];
}

export interface TrendPoint {
  date: string;
  safe: number;
  suspicious: number;
  malicious: number;
  total: number;
}

export interface ExcelStatus {
  workbook_name: string;
  cloud_storage_location: string;
  connection_status: 'CONNECTED' | 'OAUTH_REQUIRED' | 'LOCAL_STAGING' | 'ERROR';
  cloud_web_url?: string | null;
  last_successful_sync?: string | null;
  last_sync_error?: string | null;
  total_synchronized_records: number;
  pending_sync_tasks: number;
  unresolved_conflicts: number;
  oauth_configured: boolean;
  local_workbook_exists: boolean;
  note: string;
}

export interface ExcelSyncLogItem {
  id: string;
  direction: string;
  worksheet: string;
  record_id: string;
  sync_status: string;
  attempt_count: number;
  error_details?: string | null;
  synced_at: string;
}

export interface ExcelConflictItem {
  id: string;
  worksheet: string;
  record_id: string;
  field_name: string;
  pg_snapshot: Record<string, unknown>;
  excel_snapshot: Record<string, unknown>;
  pg_version: number;
  excel_version: number;
  resolution_status: string;
  resolution_note?: string | null;
  created_at: string;
  resolved_at?: string | null;
}

export interface AuditLogItem {
  id: string;
  user_id?: string | null;
  action: string;
  resource: string;
  resource_id?: string | null;
  action_status: string;
  ip_address?: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface ApiIntegrationLogItem {
  id: string;
  provider: string;
  request_type: string;
  http_status?: number | null;
  response_status: string;
  latency_ms?: number | null;
  error_details?: string | null;
  created_at: string;
}

export interface SystemSettingItem {
  id: string;
  setting_key: string;
  setting_value: string;
  is_secret: boolean;
  description?: string | null;
  updated_at: string;
}

export interface SystemHealth {
  status: string;
  database: string;
  redis: string;
  ml_engine: string;
  excel_worker: string;
  providers: Array<{
    name: string;
    configured: boolean;
    availability_status: string;
    last_checked_at?: string | null;
  }>;
}
