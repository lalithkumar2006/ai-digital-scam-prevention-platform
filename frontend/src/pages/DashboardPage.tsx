import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  FileSpreadsheet,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AppShell } from '@/components/layout/AppShell';
import {
  AlertBox,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/primitives';
import { analyticsApi } from '@/services/api';
import { extractErrorMessage, formatDateTime, getClassificationTheme } from '@/lib/utils';
import type { DashboardAnalytics, TrendPoint } from '@/types/api';

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    Promise.all([analyticsApi.dashboard(), analyticsApi.trends(14)])
      .then(([dash, tr]) => {
        if (!active) return;
        setData(dash);
        setTrends(tr.points);
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err, 'Failed to load dashboard metrics'));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <AppShell
      title="Security Operations Dashboard"
      subtitle="Live PostgreSQL telemetry, AI scan metrics, and synchronization status"
    >
      {error && <AlertBox variant="error" className="mb-5">{error}</AlertBox>}

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-xl bg-navy-900/70 border border-slate-800 animate-pulse" />
          ))}
        </div>
      ) : (
        data && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <Card>
                <CardContent className="p-5 flex items-center justify-between">
                  <div>
                    <p className="text-xs text-slate-400">Total Scans</p>
                    <p className="text-2xl font-extrabold text-white mt-1">{data.total_scans}</p>
                    <p className="text-[11px] text-emerald-400 mt-1">
                      Safe: {data.safe_scans} • Suspicious: {data.suspicious_scans}
                    </p>
                  </div>
                  <div className="h-11 w-11 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center">
                    <ScanSearch className="h-5 w-5 text-cyan-400" />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-5 flex items-center justify-between">
                  <div>
                    <p className="text-xs text-slate-400">Malicious Blocked</p>
                    <p className="text-2xl font-extrabold text-rose-400 mt-1">{data.malicious_scans}</p>
                    <p className="text-[11px] text-slate-400 mt-1">
                      Avg risk score: {data.average_risk_score.toFixed(1)}/100
                    </p>
                  </div>
                  <div className="h-11 w-11 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-center">
                    <ShieldAlert className="h-5 w-5 text-rose-400" />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-5 flex items-center justify-between">
                  <div>
                    <p className="text-xs text-slate-400">Verified Threats / Reports</p>
                    <p className="text-2xl font-extrabold text-amber-300 mt-1">
                      {data.verified_threats} / {data.total_threat_reports}
                    </p>
                    <p className="text-[11px] text-slate-400 mt-1">Active IOC intelligence</p>
                  </div>
                  <div className="h-11 w-11 rounded-xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center">
                    <AlertTriangle className="h-5 w-5 text-amber-400" />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-5 flex items-center justify-between">
                  <div>
                    <p className="text-xs text-slate-400">Excel Sync Engine</p>
                    <p className="text-sm font-bold text-cyan-300 mt-1">{data.excel_sync_status}</p>
                    <p className="text-[11px] text-slate-400 mt-1">
                      Last: {formatDateTime(data.last_excel_sync)}
                    </p>
                  </div>
                  <div className="h-11 w-11 rounded-xl bg-blue-500/10 border border-blue-500/30 flex items-center justify-center">
                    <FileSpreadsheet className="h-5 w-5 text-blue-400" />
                  </div>
                </CardContent>
              </Card>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Activity className="h-4 w-4 text-cyan-400" />
                    14-Day Threat Classification Trend
                  </CardTitle>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={trends}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#0A1226', borderColor: '#1e293b', fontSize: 12 }}
                      />
                      <Area type="monotone" dataKey="safe" stackId="1" stroke="#10B981" fill="#10B981" fillOpacity={0.25} />
                      <Area type="monotone" dataKey="suspicious" stackId="1" stroke="#F59E0B" fill="#F59E0B" fillOpacity={0.3} />
                      <Area type="monotone" dataKey="malicious" stackId="1" stroke="#F43F5E" fill="#F43F5E" fillOpacity={0.35} />
                    </AreaChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-blue-400" />
                    Scans by Category
                  </CardTitle>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.scans_by_category}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="category" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#0A1226', borderColor: '#1e293b', fontSize: 12 }}
                      />
                      <Bar dataKey="count" fill="#06B6D4" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Recent Threat Assessments</CardTitle>
                <div className="flex gap-2">
                  <Link to="/scanner">
                    <Button size="sm">Run New Scan</Button>
                  </Link>
                  <Link to="/history">
                    <Button size="sm" variant="secondary">
                      Full History
                    </Button>
                  </Link>
                </div>
              </CardHeader>
              <CardContent>
                {data.recent_scans.length === 0 ? (
                  <p className="text-xs text-slate-400">No scans recorded yet. Launch the AI Scam Scanner to run your first analysis.</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-800 text-slate-400">
                          <th className="py-2 pr-4">Category</th>
                          <th className="py-2 pr-4">Submitted Input (Masked)</th>
                          <th className="py-2 pr-4">Risk Score</th>
                          <th className="py-2 pr-4">Classification</th>
                          <th className="py-2">Timestamp</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/70">
                        {data.recent_scans.map((s) => {
                          const theme = getClassificationTheme(s.classification);
                          return (
                            <tr key={s.scan_id}>
                              <td className="py-2.5 pr-4 uppercase font-mono text-cyan-300">{s.input_category}</td>
                              <td className="py-2.5 pr-4 font-mono text-slate-200 max-w-xs truncate">
                                {s.submitted_content}
                              </td>
                              <td className="py-2.5 pr-4 font-bold text-white">{Math.round(s.risk_score)}/100</td>
                              <td className="py-2.5 pr-4">
                                <Badge className={theme.badge}>{s.classification}</Badge>
                              </td>
                              <td className="py-2.5 text-slate-400">{formatDateTime(s.scan_timestamp)}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )
      )}
    </AppShell>
  );
};
