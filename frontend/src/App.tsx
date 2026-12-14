import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from '@/context/AuthContext';
import { AdminRoute, ProtectedRoute } from '@/components/layout/RouteGuards';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage } from '@/pages/LoginPage';
import { RegisterPage } from '@/pages/RegisterPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { AIScamScannerPage } from '@/pages/AIScamScannerPage';
import { UrlAnalysisPage } from '@/pages/UrlAnalysisPage';
import { SmsAnalysisPage } from '@/pages/SmsAnalysisPage';
import { EmailAnalysisPage } from '@/pages/EmailAnalysisPage';
import { JobScamPage } from '@/pages/JobScamPage';
import { InvestmentScamPage } from '@/pages/InvestmentScamPage';
import { QrScannerPage } from '@/pages/QrScannerPage';
import { PhoneScamPage } from '@/pages/PhoneScamPage';
import { ShoppingScamPage } from '@/pages/ShoppingScamPage';
import { ThreatIntelligencePage } from '@/pages/ThreatIntelligencePage';
import { ScanHistoryPage } from '@/pages/ScanHistoryPage';
import { ThreatReportsPage } from '@/pages/ThreatReportsPage';
import { NotificationsPage } from '@/pages/NotificationsPage';
import { UserProfilePage } from '@/pages/UserProfilePage';
import { AdminDashboardPage } from '@/pages/AdminDashboardPage';
import { UserManagementPage } from '@/pages/UserManagementPage';
import { ThreatManagementPage } from '@/pages/ThreatManagementPage';
import { ModelPerformancePage } from '@/pages/ModelPerformancePage';
import { ExcelManagementPage } from '@/pages/ExcelManagementPage';
import { ExcelSyncLogsPage } from '@/pages/ExcelSyncLogsPage';
import { SettingsPage } from '@/pages/SettingsPage';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
          <Route path="/scanner" element={<ProtectedRoute><AIScamScannerPage /></ProtectedRoute>} />
          <Route path="/scan/url" element={<ProtectedRoute><UrlAnalysisPage /></ProtectedRoute>} />
          <Route path="/scan/sms" element={<ProtectedRoute><SmsAnalysisPage /></ProtectedRoute>} />
          <Route path="/scan/email" element={<ProtectedRoute><EmailAnalysisPage /></ProtectedRoute>} />
          <Route path="/scan/job" element={<ProtectedRoute><JobScamPage /></ProtectedRoute>} />
          <Route path="/scan/investment" element={<ProtectedRoute><InvestmentScamPage /></ProtectedRoute>} />
          <Route path="/scan/qr" element={<ProtectedRoute><QrScannerPage /></ProtectedRoute>} />
          <Route path="/scan/phone" element={<ProtectedRoute><PhoneScamPage /></ProtectedRoute>} />
          <Route path="/scan/shopping" element={<ProtectedRoute><ShoppingScamPage /></ProtectedRoute>} />
          <Route path="/threats" element={<ProtectedRoute><ThreatIntelligencePage /></ProtectedRoute>} />
          <Route path="/history" element={<ProtectedRoute><ScanHistoryPage /></ProtectedRoute>} />
          <Route path="/reports" element={<ProtectedRoute><ThreatReportsPage /></ProtectedRoute>} />
          <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><UserProfilePage /></ProtectedRoute>} />
          <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />

          <Route path="/admin" element={<AdminRoute><AdminDashboardPage /></AdminRoute>} />
          <Route path="/admin/users" element={<AdminRoute><UserManagementPage /></AdminRoute>} />
          <Route path="/admin/threats" element={<AdminRoute><ThreatManagementPage /></AdminRoute>} />
          <Route path="/admin/models" element={<AdminRoute><ModelPerformancePage /></AdminRoute>} />
          <Route path="/admin/excel" element={<AdminRoute><ExcelManagementPage /></AdminRoute>} />
          <Route path="/admin/excel/logs" element={<AdminRoute><ExcelSyncLogsPage /></AdminRoute>} />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
