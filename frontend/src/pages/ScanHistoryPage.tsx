import React, { useEffect, useState } from 'react';
import { Eye, History, Search } from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import { ScanReportCard } from '@/components/scanners/ScanReportCard';
import {
  AlertBox,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Modal,
  Select,
} from '@/components/ui/primitives';
import { scansApi } from '@/services/api';
import { extractErrorMessage, formatDateTime, getClassificationTheme } from '@/lib/utils';
import type { ScanReport } from '@/types/api';

export const ScanHistoryPage: React.FC = () => {
  const [items, setItems] = useState<ScanReport[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [scanType, setScanType] = useState('');
  const [classification, setClassification] = useState('');
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async (targetPage = page) => {
    setLoading(true);
    setError(null);
    try {
      const res = await scansApi.history({
        page: targetPage,
        page_size: 15,
        scan_type: scanType || undefined,
        classification: classification || undefined,
        search: search || undefined,
      });
      setItems(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch scan history'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(page);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, scanType, classification]);

  return (
    <AppShell
      title="Scan History"
      subtitle="Full audit log of submitted URLs, messages, emails, offers, phone numbers, and QR codes"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}

      <Card>
        <CardHeader>
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            <CardTitle className="flex items-center gap-2">
              <History className="h-4 w-4 text-cyan-400" />
              Recorded Scans ({total})
            </CardTitle>
            <div className="flex flex-wrap gap-2">
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search content or category..."
                className="w-48"
              />
              <Select
                value={scanType}
                onChange={(e) => {
                  setPage(1);
                  setScanType(e.target.value);
                }}
                className="w-36"
              >
                <option value="">All Categories</option>
                <option value="url">URL</option>
                <option value="sms">SMS</option>
                <option value="email">Email</option>
                <option value="job">Job</option>
                <option value="investment">Investment</option>
                <option value="qr">QR Code</option>
                <option value="phone">Phone</option>
                <option value="shopping">Shopping</option>
              </Select>
              <Select
                value={classification}
                onChange={(e) => {
                  setPage(1);
                  setClassification(e.target.value);
                }}
                className="w-36"
              >
                <option value="">All Verdicts</option>
                <option value="Safe">Safe</option>
                <option value="Suspicious">Suspicious</option>
                <option value="Malicious">Malicious</option>
              </Select>
              <Button
                size="sm"
                onClick={() => {
                  setPage(1);
                  void load(1);
                }}
              >
                <Search className="h-3.5 w-3.5" /> Apply
              </Button>
            </div>
          </div>
        </CardHeader>

        <CardContent>
          {loading ? (
            <p className="text-xs text-slate-400">Loading scan records from PostgreSQL...</p>
          ) : items.length === 0 ? (
            <p className="text-xs text-slate-400">No scans match the current filters.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2.5 pr-3">Category</th>
                    <th className="py-2.5 pr-3">Submitted Content</th>
                    <th className="py-2.5 pr-3">Risk Score</th>
                    <th className="py-2.5 pr-3">Confidence</th>
                    <th className="py-2.5 pr-3">Classification</th>
                    <th className="py-2.5 pr-3">Timestamp</th>
                    <th className="py-2.5">Report</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {items.map((scan) => {
                    const theme = getClassificationTheme(scan.classification);
                    return (
                      <tr key={scan.scan_id}>
                        <td className="py-2.5 pr-3 font-mono uppercase text-cyan-300">
                          {scan.input_category}
                        </td>
                        <td className="py-2.5 pr-3 font-mono text-slate-200 max-w-xs truncate">
                          {scan.submitted_content}
                        </td>
                        <td className="py-2.5 pr-3 font-bold text-white">
                          {Math.round(scan.risk_score)}/100
                        </td>
                        <td className="py-2.5 pr-3 text-slate-300">
                          {(scan.model_confidence * 100).toFixed(0)}%
                        </td>
                        <td className="py-2.5 pr-3">
                          <Badge className={theme.badge}>{scan.classification}</Badge>
                        </td>
                        <td className="py-2.5 pr-3 text-slate-400">{formatDateTime(scan.scan_timestamp)}</td>
                        <td className="py-2.5">
                          <Button size="sm" variant="ghost" onClick={() => setSelected(scan)}>
                            <Eye className="h-3.5 w-3.5" /> View
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
            <span>
              Page {page} of {Math.max(1, Math.ceil(total / 15))}
            </span>
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <Button
                size="sm"
                variant="secondary"
                disabled={page * 15 >= total}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      <Modal open={!!selected} onClose={() => setSelected(null)} title="Structured Threat Report">
        {selected && <ScanReportCard report={selected} />}
      </Modal>
    </AppShell>
  );
};
