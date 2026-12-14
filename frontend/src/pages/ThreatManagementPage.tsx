import React, { useEffect, useState } from 'react';
import { Database } from 'lucide-react';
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
import { adminApi, threatsApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { ThreatItem, ThreatReportItem } from '@/types/api';

export const ThreatManagementPage: React.FC = () => {
  const [reports, setReports] = useState<ThreatReportItem[]>([]);
  const [threats, setThreats] = useState<ThreatItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = async () => {
    try {
      const [rep, thr] = await Promise.all([
        adminApi.reports({ page: 1, page_size: 25 }),
        threatsApi.list({ page: 1, page_size: 25 }),
      ]);
      setReports(rep.items);
      setThreats(thr.items);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load threat governance data'));
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleReviewReport = async (id: string, status: string) => {
    setError(null);
    setFeedback(null);
    try {
      const updated = await adminApi.reviewReport(id, {
        report_status: status,
        reviewer_notes: `Reviewed via Admin Portal -> ${status}`,
      });
      setReports((prev) => prev.map((r) => (r.id === id ? updated : r)));
      setFeedback(`Report ${id.slice(0, 8)} marked as ${status}.`);
      await load();
    } catch (err) {
      setError(extractErrorMessage(err, 'Report update failed'));
    }
  };

  const handleVerifyThreat = async (id: string, verification_status: string) => {
    setError(null);
    setFeedback(null);
    try {
      const updated = await adminApi.verifyThreat(id, { verification_status });
      setThreats((prev) => prev.map((t) => (t.id === id ? updated : t)));
      setFeedback(`Threat IOC ${id.slice(0, 8)} verification updated to ${verification_status}.`);
    } catch (err) {
      setError(extractErrorMessage(err, 'Threat verification failed'));
    }
  };

  return (
    <AppShell
      title="Threat & Report Governance"
      subtitle="Verify community threat reports, promote confirmed scams to IOCs, and curate threat intelligence"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
      {feedback && <AlertBox variant="success" className="mb-4">{feedback}</AlertBox>}

      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Database className="h-4 w-4 text-amber-400" />
              User Threat Reports Queue ({reports.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {reports.length === 0 ? (
              <p className="text-xs text-slate-400">No threat reports awaiting review.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400">
                      <th className="py-2 pr-3">Type</th>
                      <th className="py-2 pr-3">Indicator</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 pr-3">Submitted</th>
                      <th className="py-2">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {reports.map((r) => (
                      <tr key={r.id}>
                        <td className="py-2.5 pr-3 font-mono text-cyan-300">{r.threat_type}</td>
                        <td className="py-2.5 pr-3 font-mono text-white max-w-xs truncate">{r.target_indicator}</td>
                        <td className="py-2.5 pr-3">
                          <Badge className="bg-slate-800 text-slate-200 border-slate-700">{r.report_status}</Badge>
                        </td>
                        <td className="py-2.5 pr-3 text-slate-400">{formatDateTime(r.created_at)}</td>
                        <td className="py-2.5 flex gap-2">
                          <Button size="sm" onClick={() => void handleReviewReport(r.id, 'verified')}>
                            Verify & Promote
                          </Button>
                          <Button size="sm" variant="danger" onClick={() => void handleReviewReport(r.id, 'rejected')}>
                            Reject
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Threat Intelligence Indicators ({threats.length})</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2 pr-3">Type</th>
                    <th className="py-2 pr-3">Value</th>
                    <th className="py-2 pr-3">Source</th>
                    <th className="py-2 pr-3">Verification</th>
                    <th className="py-2">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {threats.map((t) => (
                    <tr key={t.id}>
                      <td className="py-2.5 pr-3 font-mono text-cyan-300">{t.indicator_type}</td>
                      <td className="py-2.5 pr-3 font-mono text-white max-w-xs truncate">{t.indicator_value}</td>
                      <td className="py-2.5 pr-3 text-slate-400">{t.threat_source}</td>
                      <td className="py-2.5 pr-3">{t.verification_status}</td>
                      <td className="py-2.5 flex gap-2">
                        <Button size="sm" variant="secondary" onClick={() => void handleVerifyThreat(t.id, 'verified')}>
                          Verify
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => void handleVerifyThreat(t.id, 'false_positive')}>
                          False Positive
                        </Button>
                      </td>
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
