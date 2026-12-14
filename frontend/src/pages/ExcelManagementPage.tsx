import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  Cloud,
  Download,
  ExternalLink,
  FileSpreadsheet,
  History,
  Link2,
  RefreshCw,
  Wrench,
} from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import {
  AlertBox,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Modal,
} from '@/components/ui/primitives';
import { excelApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { ExcelConflictItem, ExcelStatus } from '@/types/api';

export const ExcelManagementPage: React.FC = () => {
  const [status, setStatus] = useState<ExcelStatus | null>(null);
  const [conflicts, setConflicts] = useState<ExcelConflictItem[]>([]);
  const [conflictModalOpen, setConflictModalOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);

  const load = async () => {
    try {
      const [st, conf] = await Promise.all([
        excelApi.status(),
        excelApi.conflicts({ status: 'OPEN' }),
      ]);
      setStatus(st);
      setConflicts(conf.items);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch Excel synchronization status'));
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const runAction = async (name: string, fn: () => Promise<void>) => {
    setBusyAction(name);
    setError(null);
    setFeedback(null);
    try {
      await fn();
      await load();
    } catch (err) {
      setError(extractErrorMessage(err, `Action '${name}' failed`));
    } finally {
      setBusyAction(null);
    }
  };

  const handleConnect = () =>
    runAction('connect', async () => {
      const res = await excelApi.connect();
      if (res.auth_url) {
        window.open(res.auth_url, '_blank', 'noopener,noreferrer');
      }
      setFeedback(res.message);
    });

  const handleGenerate = () =>
    runAction('generate', async () => {
      const res = await excelApi.generate();
      setFeedback(res.message);
    });

  const handleRebuild = () =>
    runAction('rebuild', async () => {
      const res = await excelApi.rebuild();
      setFeedback(res.message);
    });

  const handleSync = () =>
    runAction('sync', async () => {
      const res = await excelApi.syncNow('bidirectional');
      setFeedback(`${res.message} (Processed: ${res.processed}, Conflicts: ${res.conflicts})`);
    });

  const handleDownload = () =>
    runAction('download', async () => {
      const blob = await excelApi.downloadBlob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = status?.workbook_name || 'Digital_Scam_Prevention_Database.xlsx';
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      setFeedback('Exported static point-in-time .xlsx snapshot from PostgreSQL.');
    });

  const handleResolve = async (id: string, strategy: 'keep_postgres' | 'apply_excel') => {
    await runAction('resolve', async () => {
      await excelApi.resolveConflict(id, {
        strategy,
        note: `Resolved via Excel Management UI using ${strategy}`,
      });
      setFeedback(`Conflict resolved with strategy: ${strategy}.`);
    });
  };

  return (
    <AppShell
      title="Excel Database Management"
      subtitle="PostgreSQL authoritative store with controlled bidirectional OneDrive/SharePoint Excel synchronization"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
      {feedback && <AlertBox variant="success" className="mb-4">{feedback}</AlertBox>}

      {status && (
        <div className="space-y-6">
          <AlertBox variant={status.connection_status === 'CONNECTED' ? 'info' : 'warning'} title="Cloud Workbook Architecture Notice">
            {status.note}
          </AlertBox>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardContent className="p-4 space-y-1">
                <p className="text-xs text-slate-400">Connected Workbook</p>
                <p className="text-sm font-bold font-mono text-white truncate">{status.workbook_name}</p>
                <p className="text-[11px] text-cyan-300 truncate">{status.cloud_storage_location}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 space-y-1">
                <p className="text-xs text-slate-400">Connection Status</p>
                <Badge
                  className={
                    status.connection_status === 'CONNECTED'
                      ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                      : 'bg-amber-500/15 text-amber-300 border-amber-500/40'
                  }
                >
                  {status.connection_status}
                </Badge>
                <p className="text-[11px] text-slate-400 pt-1">
                  Last Sync: {formatDateTime(status.last_successful_sync)}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 space-y-1">
                <p className="text-xs text-slate-400">Synchronized Records / Outbox</p>
                <p className="text-xl font-extrabold text-white">
                  {status.total_synchronized_records}{' '}
                  <span className="text-xs font-normal text-amber-300">
                    ({status.pending_sync_tasks} pending)
                  </span>
                </p>
                <p className="text-[11px] text-slate-400">
                  Error: {status.last_sync_error || 'None'}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 space-y-1">
                <p className="text-xs text-slate-400">Synchronization Conflicts</p>
                <p className="text-xl font-extrabold text-rose-400">{status.unresolved_conflicts}</p>
                <p className="text-[11px] text-slate-400">Optimistic row-version protection</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileSpreadsheet className="h-4 w-4 text-emerald-400" />
                Synchronization & Workbook Controls
              </CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-3">
              <Button onClick={() => void handleConnect()} disabled={!!busyAction}>
                <Link2 className="h-4 w-4" />
                Connect Excel Account (OAuth)
              </Button>
              <Button variant="secondary" onClick={() => void handleGenerate()} disabled={!!busyAction}>
                <FileSpreadsheet className="h-4 w-4" />
                Generate Excel Workbook
              </Button>
              <Button variant="secondary" onClick={() => void handleDownload()} disabled={!!busyAction}>
                <Download className="h-4 w-4" />
                Download Excel Workbook
              </Button>
              <Button
                variant="outline"
                disabled={!status.cloud_web_url}
                onClick={() => status.cloud_web_url && window.open(status.cloud_web_url, '_blank', 'noopener,noreferrer')}
              >
                <ExternalLink className="h-4 w-4" />
                Open Connected Workbook
              </Button>
              <Button variant="primary" onClick={() => void handleSync()} disabled={!!busyAction}>
                <RefreshCw className={`h-4 w-4 ${busyAction === 'sync' ? 'animate-spin' : ''}`} />
                Sync Now
              </Button>
              <Link to="/admin/excel/logs">
                <Button variant="secondary">
                  <History className="h-4 w-4" />
                  View Synchronization Logs
                </Button>
              </Link>
              <Button variant="outline" onClick={() => setConflictModalOpen(true)}>
                <AlertTriangle className="h-4 w-4 text-amber-400" />
                Resolve Conflicts ({conflicts.length})
              </Button>
              <Button variant="danger" onClick={() => void handleRebuild()} disabled={!!busyAction}>
                <Wrench className="h-4 w-4" />
                Rebuild Workbook
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Cloud className="h-4 w-4 text-cyan-400" />
                Worksheet Governance & Editable Field Matrix (11 Sheets)
              </CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2 pr-3">Worksheet</th>
                    <th className="py-2 pr-3">Sync Direction</th>
                    <th className="py-2 pr-3">Editable Columns in Excel</th>
                    <th className="py-2">Protected / Read-Only Fields</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  <tr>
                    <td className="py-2 pr-3 font-medium text-white">1. Users</td>
                    <td className="py-2 pr-3 font-mono text-cyan-300">Bidirectional</td>
                    <td className="py-2 pr-3 text-emerald-300">Account Status</td>
                    <td className="py-2 text-slate-400">User ID, Full Name, Email, Role, Dates (No passwords ever exported)</td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-white">2. Scan History & 3. Scan Results</td>
                    <td className="py-2 pr-3 font-mono text-blue-300">PG → Excel</td>
                    <td className="py-2 pr-3 text-slate-500">None (Immutable)</td>
                    <td className="py-2 text-slate-400">All scan & explainability columns</td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-white">4. Threat Intelligence</td>
                    <td className="py-2 pr-3 font-mono text-cyan-300">Bidirectional</td>
                    <td className="py-2 pr-3 text-emerald-300">Threat Category, Reputation, Verification Status</td>
                    <td className="py-2 text-slate-400">Threat ID, Indicator Type/Value, Threat Source, Timestamps</td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-white">5. Threat Reports</td>
                    <td className="py-2 pr-3 font-mono text-cyan-300">Bidirectional</td>
                    <td className="py-2 pr-3 text-emerald-300">Report Status</td>
                    <td className="py-2 text-slate-400">Report ID, Submitted By, Description, Evidence, Dates</td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-white">6. Notifications</td>
                    <td className="py-2 pr-3 font-mono text-cyan-300">Bidirectional</td>
                    <td className="py-2 pr-3 text-emerald-300">Read Status</td>
                    <td className="py-2 text-slate-400">Notification ID, User ID, Type, Message, Created Date</td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-white">7–11. Evaluations, API Logs, Audits, Sync Logs, Summary</td>
                    <td className="py-2 pr-3 font-mono text-blue-300">PG → Excel</td>
                    <td className="py-2 pr-3 text-slate-500">None (Read-Only / Formula)</td>
                    <td className="py-2 text-slate-400">All metrics, logs, and KPI dashboard formulas</td>
                  </tr>
                </tbody>
              </table>
            </CardContent>
          </Card>
        </div>
      )}

      <Modal
        open={conflictModalOpen}
        onClose={() => setConflictModalOpen(false)}
        title={`Synchronization Conflicts (${conflicts.length})`}
      >
        {conflicts.length === 0 ? (
          <p className="text-xs text-slate-400">No unresolved synchronization conflicts.</p>
        ) : (
          <div className="space-y-4">
            {conflicts.map((c) => (
              <div key={c.id} className="rounded-lg border border-slate-800 bg-navy-950 p-4 space-y-3 text-xs">
                <div className="flex justify-between items-center">
                  <span className="font-mono text-cyan-300">
                    {c.worksheet} • Record {c.record_id} ({c.field_name})
                  </span>
                  <Badge className="bg-rose-500/15 text-rose-300 border-rose-500/40">
                    PG v{c.pg_version} vs Excel v{c.excel_version}
                  </Badge>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <div className="rounded border border-slate-800 p-2.5">
                    <p className="text-slate-400 mb-1 font-semibold">PostgreSQL Value</p>
                    <pre className="text-[11px] text-emerald-300 whitespace-pre-wrap">
                      {JSON.stringify(c.pg_snapshot, null, 2)}
                    </pre>
                  </div>
                  <div className="rounded border border-slate-800 p-2.5">
                    <p className="text-slate-400 mb-1 font-semibold">Excel Value</p>
                    <pre className="text-[11px] text-amber-300 whitespace-pre-wrap">
                      {JSON.stringify(c.excel_snapshot, null, 2)}
                    </pre>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="secondary" onClick={() => void handleResolve(c.id, 'keep_postgres')}>
                    Keep PostgreSQL
                  </Button>
                  <Button size="sm" variant="primary" onClick={() => void handleResolve(c.id, 'apply_excel')}>
                    Apply Excel Edit
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </AppShell>
  );
};
