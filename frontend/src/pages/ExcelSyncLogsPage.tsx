import React, { useEffect, useState } from 'react';
import { History } from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import {
  AlertBox,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Select,
} from '@/components/ui/primitives';
import { excelApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { ExcelSyncLogItem } from '@/types/api';

export const ExcelSyncLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<ExcelSyncLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [direction, setDirection] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [error, setError] = useState<string | null>(null);

  const load = async (targetPage = page) => {
    try {
      const res = await excelApi.syncLogs({
        page: targetPage,
        page_size: 20,
        direction: direction || undefined,
        status: statusFilter || undefined,
      });
      setLogs(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Excel synchronization logs'));
    }
  };

  useEffect(() => {
    void load(page);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, direction, statusFilter]);

  return (
    <AppShell
      title="Excel Synchronization Logs"
      subtitle="Trace every PG-to-Excel outbox push, Excel-to-PG delta pull, reconciliation, and validation error"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}

      <Card>
        <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <CardTitle className="flex items-center gap-2">
            <History className="h-4 w-4 text-cyan-400" />
            Sync Event Ledger ({total})
          </CardTitle>
          <div className="flex gap-2">
            <Select value={direction} onChange={(e) => setDirection(e.target.value)} className="w-40">
              <option value="">All Directions</option>
              <option value="PG_TO_EXCEL">PG → Excel</option>
              <option value="EXCEL_TO_PG">Excel → PG</option>
              <option value="REBUILD">Rebuild</option>
              <option value="RECONCILE">Reconcile</option>
            </Select>
            <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="w-36">
              <option value="">All Statuses</option>
              <option value="SUCCESS">SUCCESS</option>
              <option value="CONFLICT">CONFLICT</option>
              <option value="REJECTED">REJECTED</option>
              <option value="FAILED">FAILED</option>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2 pr-3">Direction</th>
                  <th className="py-2 pr-3">Worksheet</th>
                  <th className="py-2 pr-3">Record ID</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Attempts</th>
                  <th className="py-2 pr-3">Error Details</th>
                  <th className="py-2">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="py-2.5 pr-3 font-mono text-cyan-300">{l.direction}</td>
                    <td className="py-2.5 pr-3 text-white">{l.worksheet}</td>
                    <td className="py-2.5 pr-3 font-mono text-slate-300">{l.record_id}</td>
                    <td className="py-2.5 pr-3">
                      <Badge
                        className={
                          l.sync_status === 'SUCCESS'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                            : l.sync_status === 'CONFLICT'
                              ? 'bg-amber-500/15 text-amber-300 border-amber-500/40'
                              : 'bg-rose-500/15 text-rose-300 border-rose-500/40'
                        }
                      >
                        {l.sync_status}
                      </Badge>
                    </td>
                    <td className="py-2.5 pr-3">{l.attempt_count}</td>
                    <td className="py-2.5 pr-3 text-slate-400 max-w-xs truncate">{l.error_details || '—'}</td>
                    <td className="py-2.5 text-slate-400">{formatDateTime(l.synced_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 flex justify-between items-center text-xs text-slate-400">
            <span>Page {page}</span>
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <Button size="sm" variant="secondary" disabled={page * 20 >= total} onClick={() => setPage((p) => p + 1)}>
                Next
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </AppShell>
  );
};
