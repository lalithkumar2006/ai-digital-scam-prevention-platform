import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, Cpu, Database, FileSpreadsheet, Server, ShieldAlert, Users } from 'lucide-react';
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
import { adminApi, analyticsApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { AuditLogItem, DashboardAnalytics, SystemHealth } from '@/types/api';

export const AdminDashboardPage: React.FC = () => {
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [dash, setDash] = useState<DashboardAnalytics | null>(null);
  const [audits, setAudits] = useState<AuditLogItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      adminApi.health(),
      analyticsApi.dashboard(),
      adminApi.auditLogs({ page: 1, page_size: 10 }),
    ])
      .then(([h, d, a]) => {
        setHealth(h);
        setDash(d);
        setAudits(a.items);
      })
      .catch((err) => setError(extractErrorMessage(err, 'Failed to load admin overview')));
  }, []);

  return (
    <AppShell
      title="Administrator Command Center"
      subtitle="System health, RBAC governance, threat verification, model telemetry, and Excel synchronization"
    >
      {error && <AlertBox variant="error" className="mb-5">{error}</AlertBox>}

      <div className="space-y-6">
        {dash && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardContent className="p-5 flex items-center justify-between">
                <div>
                  <p className="text-xs text-slate-400">Registered Users</p>
                  <p className="text-2xl font-extrabold text-white mt-1">{dash.total_users}</p>
                </div>
                <Users className="h-6 w-6 text-blue-400" />
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5 flex items-center justify-between">
                <div>
                  <p className="text-xs text-slate-400">Total Scans</p>
                  <p className="text-2xl font-extrabold text-cyan-300 mt-1">{dash.total_scans}</p>
                </div>
                <Activity className="h-6 w-6 text-cyan-400" />
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5 flex items-center justify-between">
                <div>
                  <p className="text-xs text-slate-400">Verified Threats</p>
                  <p className="text-2xl font-extrabold text-amber-300 mt-1">{dash.verified_threats}</p>
                </div>
                <ShieldAlert className="h-6 w-6 text-amber-400" />
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5 flex items-center justify-between">
                <div>
                  <p className="text-xs text-slate-400">Excel Sync State</p>
                  <p className="text-sm font-bold text-emerald-300 mt-1">{dash.excel_sync_status}</p>
                </div>
                <FileSpreadsheet className="h-6 w-6 text-emerald-400" />
              </CardContent>
            </Card>
          </div>
        )}

        {health && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Server className="h-4 w-4 text-cyan-400" />
                  Core Infrastructure Health
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                {[
                  { label: 'PostgreSQL Database', value: health.database },
                  { label: 'Redis Cache & Rate Limiter', value: health.redis },
                  { label: 'ML & Explainability Engine', value: health.ml_engine },
                  { label: 'Excel Bidirectional Worker', value: health.excel_worker },
                ].map((row) => (
                  <div key={row.label} className="flex items-center justify-between border-b border-slate-800 pb-2">
                    <span className="text-slate-300">{row.label}</span>
                    <Badge
                      className={
                        row.value.toLowerCase().includes('healthy') || row.value.toLowerCase().includes('ready')
                          ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                          : 'bg-amber-500/15 text-amber-300 border-amber-500/40'
                      }
                    >
                      {row.value}
                    </Badge>
                  </div>
                ))}
                <div className="flex flex-wrap gap-2 pt-2">
                  <Link to="/admin/users">
                    <Button size="sm" variant="secondary">Manage Users</Button>
                  </Link>
                  <Link to="/admin/threats">
                    <Button size="sm" variant="secondary">Review Threats</Button>
                  </Link>
                  <Link to="/admin/models">
                    <Button size="sm" variant="secondary">ML Benchmarks</Button>
                  </Link>
                  <Link to="/admin/excel">
                    <Button size="sm">Excel Management</Button>
                  </Link>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Cpu className="h-4 w-4 text-blue-400" />
                  External Threat Intel Providers
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2.5 text-xs">
                {health.providers.map((p) => (
                  <div key={p.name} className="flex items-center justify-between border-b border-slate-800 pb-2">
                    <div>
                      <p className="font-medium text-white">{p.name}</p>
                      <p className="text-[11px] text-slate-500">
                        {p.configured ? 'Credentials configured' : 'API key not configured'}
                      </p>
                    </div>
                    <Badge
                      className={
                        p.availability_status === 'AVAILABLE'
                          ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                          : 'bg-slate-700/40 text-slate-300 border-slate-600/50'
                      }
                    >
                      {p.availability_status}
                    </Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Database className="h-4 w-4 text-cyan-400" />
              Recent Administrative Audit Trail
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2 pr-3">Action</th>
                    <th className="py-2 pr-3">Resource</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2 pr-3">IP Address</th>
                    <th className="py-2">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {audits.map((a) => (
                    <tr key={a.id}>
                      <td className="py-2.5 pr-3 font-mono text-cyan-300">{a.action}</td>
                      <td className="py-2.5 pr-3 text-slate-200">{a.resource}</td>
                      <td className="py-2.5 pr-3">
                        <Badge
                          className={
                            a.action_status === 'SUCCESS'
                              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                              : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                          }
                        >
                          {a.action_status}
                        </Badge>
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-slate-400">{a.ip_address || '—'}</td>
                      <td className="py-2.5 text-slate-400">{formatDateTime(a.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
};
