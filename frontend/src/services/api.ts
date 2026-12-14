import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios';
import type {
  ApiIntegrationLogItem,
  AuditLogItem,
  AuthTokenResponse,
  DashboardAnalytics,
  ExcelConflictItem,
  ExcelStatus,
  ExcelSyncLogItem,
  ModelEvaluationItem,
  NotificationItem,
  PaginatedResponse,
  ScanReport,
  SystemHealth,
  SystemSettingItem,
  ThreatItem,
  ThreatReportItem,
  TrendPoint,
  User,
} from '@/types/api';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

let accessTokenStore: string | null = null;
let refreshTokenStore: string | null = sessionStorage.getItem('aegis_refresh_token');

export function setAuthTokens(access: string | null, refresh: string | null) {
  accessTokenStore = access;
  refreshTokenStore = refresh;
  if (refresh) {
    sessionStorage.setItem('aegis_refresh_token', refresh);
  } else {
    sessionStorage.removeItem('aegis_refresh_token');
  }
}

export function getAccessToken(): string | null {
  return accessTokenStore;
}

export function getRefreshToken(): string | null {
  return refreshTokenStore;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessTokenStore) {
    config.headers.Authorization = `Bearer ${accessTokenStore}`;
  }
  return config;
});

let isRefreshing = false;
let pendingQueue: Array<{
  resolve: (token: string | null) => void;
  reject: (err: unknown) => void;
}> = [];

function flushQueue(error: unknown, token: string | null) {
  pendingQueue.forEach((prom) => {
    if (error) prom.reject(error);
    else prom.resolve(token);
  });
  pendingQueue = [];
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    if (error.response?.status === 401 && !originalRequest?._retry && refreshTokenStore) {
      if (originalRequest.url?.includes('/auth/refresh') || originalRequest.url?.includes('/auth/login')) {
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          pendingQueue.push({
            resolve: (token) => {
              if (token) originalRequest.headers.Authorization = `Bearer ${token}`;
              resolve(apiClient(originalRequest));
            },
            reject,
          });
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        const res = await axios.post<AuthTokenResponse>(`${API_BASE_URL}/auth/refresh`, {
          refresh_token: refreshTokenStore,
        });
        setAuthTokens(res.data.access_token, res.data.refresh_token);
        flushQueue(null, res.data.access_token);
        originalRequest.headers.Authorization = `Bearer ${res.data.access_token}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        setAuthTokens(null, null);
        flushQueue(refreshError, null);
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  register: (payload: { full_name: string; email: string; password: string }) =>
    apiClient.post<AuthTokenResponse>('/auth/register', payload).then((r) => r.data),
  login: (payload: { email: string; password: string }) =>
    apiClient.post<AuthTokenResponse>('/auth/login', payload).then((r) => r.data),
  refresh: (refresh_token: string) =>
    apiClient.post<AuthTokenResponse>('/auth/refresh', { refresh_token }).then((r) => r.data),
  logout: (refresh_token?: string | null) =>
    apiClient.post('/auth/logout', { refresh_token }).then((r) => r.data),
  me: () => apiClient.get<User>('/auth/me').then((r) => r.data),
  updateProfile: (payload: { full_name?: string; current_password?: string; new_password?: string }) =>
    apiClient.put<User>('/auth/me', payload).then((r) => r.data),
};

export const scansApi = {
  scanUrl: (payload: { url: string; context?: string }) =>
    apiClient.post<ScanReport>('/scans/url', payload).then((r) => r.data),
  scanMessage: (payload: { message: string; sender?: string }) =>
    apiClient.post<ScanReport>('/scans/message', payload).then((r) => r.data),
  scanEmail: (payload: { subject: string; sender_email: string; body: string; headers?: string }) =>
    apiClient.post<ScanReport>('/scans/email', payload).then((r) => r.data),
  scanJob: (payload: {
    job_title: string;
    company_name: string;
    recruiter_email?: string;
    salary_offered?: string;
    description: string;
    requests_payment?: boolean;
  }) => apiClient.post<ScanReport>('/scans/job', payload).then((r) => r.data),
  scanInvestment: (payload: {
    platform_name: string;
    promised_return: string;
    pitch_text: string;
    contact_channel?: string;
    url?: string;
  }) => apiClient.post<ScanReport>('/scans/investment', payload).then((r) => r.data),
  scanPhone: (payload: { phone_number: string; country_code?: string; context?: string }) =>
    apiClient.post<ScanReport>('/scans/phone', payload).then((r) => r.data),
  scanShopping: (payload: {
    store_name: string;
    store_url?: string;
    product_description: string;
    listed_price?: string;
    payment_methods?: string;
  }) => apiClient.post<ScanReport>('/scans/shopping', payload).then((r) => r.data),
  scanQr: (formData: FormData) =>
    apiClient
      .post<ScanReport>('/scans/qr', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data),
  history: (params?: {
    page?: number;
    page_size?: number;
    scan_type?: string;
    classification?: string;
    search?: string;
  }) => apiClient.get<PaginatedResponse<ScanReport>>('/scans/history', { params }).then((r) => r.data),
  getScan: (scanId: string) => apiClient.get<ScanReport>(`/scans/${scanId}`).then((r) => r.data),
};

export const threatsApi = {
  list: (params?: {
    page?: number;
    page_size?: number;
    indicator_type?: string;
    verification_status?: string;
    search?: string;
  }) => apiClient.get<PaginatedResponse<ThreatItem>>('/threats', { params }).then((r) => r.data),
  getById: (id: string) => apiClient.get<ThreatItem>(`/threats/${id}`).then((r) => r.data),
  listReports: (params?: { page?: number; page_size?: number; status?: string }) =>
    apiClient.get<PaginatedResponse<ThreatReportItem>>('/threat-reports', { params }).then((r) => r.data),
  createReport: (payload: {
    threat_type: string;
    target_indicator: string;
    description: string;
    evidence_reference?: string;
  }) => apiClient.post<ThreatReportItem>('/threat-reports', payload).then((r) => r.data),
};

export const analyticsApi = {
  dashboard: () => apiClient.get<DashboardAnalytics>('/analytics/dashboard').then((r) => r.data),
  trends: (days = 14) =>
    apiClient.get<{ points: TrendPoint[] }>('/analytics/trends', { params: { days } }).then((r) => r.data),
};

export const notificationsApi = {
  list: (params?: { page?: number; page_size?: number; unread_only?: boolean }) =>
    apiClient.get<PaginatedResponse<NotificationItem>>('/notifications', { params }).then((r) => r.data),
  markRead: (id: string) => apiClient.patch<NotificationItem>(`/notifications/${id}/read`).then((r) => r.data),
  markAllRead: () => apiClient.post('/notifications/read-all').then((r) => r.data),
};

export const excelApi = {
  status: () => apiClient.get<ExcelStatus>('/excel/status').then((r) => r.data),
  connect: () => apiClient.post<{ auth_url?: string; mode: string; message: string }>('/excel/connect').then((r) => r.data),
  generate: () => apiClient.post<{ status: string; workbook_path: string; message: string }>('/excel/generate').then((r) => r.data),
  rebuild: () => apiClient.post<{ status: string; synced_records: number; message: string }>('/excel/rebuild').then((r) => r.data),
  syncNow: (direction: 'bidirectional' | 'pg_to_excel' | 'excel_to_pg' = 'bidirectional') =>
    apiClient.post<{ status: string; processed: number; conflicts: number; message: string }>('/excel/sync', { direction }).then((r) => r.data),
  downloadUrl: () => `${API_BASE_URL}/excel/download`,
  downloadBlob: () => apiClient.get('/excel/download', { responseType: 'blob' }).then((r) => r.data),
  syncLogs: (params?: { page?: number; page_size?: number; worksheet?: string; direction?: string; status?: string }) =>
    apiClient.get<PaginatedResponse<ExcelSyncLogItem>>('/excel/sync-logs', { params }).then((r) => r.data),
  conflicts: (params?: { status?: string }) =>
    apiClient.get<PaginatedResponse<ExcelConflictItem>>('/excel/conflicts', { params }).then((r) => r.data),
  resolveConflict: (id: string, payload: { strategy: 'keep_postgres' | 'apply_excel'; note?: string }) =>
    apiClient.post<ExcelConflictItem>(`/excel/conflicts/${id}/resolve`, payload).then((r) => r.data),
};

export const adminApi = {
  health: () => apiClient.get<SystemHealth>('/admin/health').then((r) => r.data),
  users: (params?: { page?: number; page_size?: number; search?: string; status?: string }) =>
    apiClient.get<PaginatedResponse<User>>('/admin/users', { params }).then((r) => r.data),
  updateUserStatus: (userId: string, account_status: string) =>
    apiClient.patch<User>(`/admin/users/${userId}/status`, { account_status }).then((r) => r.data),
  updateUserRole: (userId: string, role_name: string) =>
    apiClient.patch<User>(`/admin/users/${userId}/role`, { role_name }).then((r) => r.data),
  reports: (params?: { page?: number; page_size?: number; status?: string }) =>
    apiClient.get<PaginatedResponse<ThreatReportItem>>('/admin/reports', { params }).then((r) => r.data),
  reviewReport: (reportId: string, payload: { report_status: string; reviewer_notes?: string }) =>
    apiClient.patch<ThreatReportItem>(`/admin/reports/${reportId}`, payload).then((r) => r.data),
  verifyThreat: (threatId: string, payload: { verification_status: string; reputation?: string; threat_category?: string }) =>
    apiClient.patch<ThreatItem>(`/admin/threats/${threatId}`, payload).then((r) => r.data),
  models: () => apiClient.get<{ models: ModelEvaluationItem[] }>('/admin/models').then((r) => r.data),
  activateModel: (modelVersionId: string) =>
    apiClient.post(`/admin/models/${modelVersionId}/activate`).then((r) => r.data),
  auditLogs: (params?: { page?: number; page_size?: number; resource?: string }) =>
    apiClient.get<PaginatedResponse<AuditLogItem>>('/admin/audit-logs', { params }).then((r) => r.data),
  integrationLogs: (params?: { page?: number; page_size?: number; provider?: string }) =>
    apiClient.get<PaginatedResponse<ApiIntegrationLogItem>>('/admin/integration-logs', { params }).then((r) => r.data),
  settings: () => apiClient.get<{ settings: SystemSettingItem[] }>('/admin/settings').then((r) => r.data),
  updateSetting: (setting_key: string, setting_value: string) =>
    apiClient.put<SystemSettingItem>('/admin/settings', { setting_key, setting_value }).then((r) => r.data),
};
