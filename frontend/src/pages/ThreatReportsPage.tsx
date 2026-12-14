import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { AlertTriangle, Send } from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import {
  AlertBox,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Select,
  Textarea,
} from '@/components/ui/primitives';
import { threatsApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { ThreatReportItem } from '@/types/api';

const reportSchema = z.object({
  threat_type: z.string().min(2),
  target_indicator: z.string().min(3, 'Enter the suspicious URL, phone, email, or account').max(512),
  description: z.string().min(10, 'Describe what occurred (minimum 10 characters)').max(3000),
  evidence_reference: z.string().max(500).optional(),
});

type ReportForm = z.infer<typeof reportSchema>;

export const ThreatReportsPage: React.FC = () => {
  const [reports, setReports] = useState<ThreatReportItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ReportForm>({
    resolver: zodResolver(reportSchema),
    defaultValues: { threat_type: 'phishing_url' },
  });

  const loadReports = async () => {
    try {
      const res = await threatsApi.listReports({ page: 1, page_size: 25 });
      setReports(res.items);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load threat reports'));
    }
  };

  useEffect(() => {
    void loadReports();
  }, []);

  const onSubmit = async (values: ReportForm) => {
    setError(null);
    setSuccess(null);
    try {
      await threatsApi.createReport(values);
      setSuccess('Threat report submitted to PostgreSQL and queued for Excel synchronization.');
      reset();
      await loadReports();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to submit threat report'));
    }
  };

  return (
    <AppShell
      title="User Threat Reports"
      subtitle="Report phishing links, scam phone numbers, fraudulent jobs, or crypto lures for analyst review"
    >
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-400" />
              Report a Digital Scam
            </CardTitle>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            {success && <AlertBox variant="success" className="mb-4">{success}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <Label htmlFor="threat_type">Threat Type</Label>
                <Select id="threat_type" {...register('threat_type')}>
                  <option value="phishing_url">Phishing Website / URL</option>
                  <option value="sms_scam">SMS Smishing</option>
                  <option value="email_phishing">Email Phishing</option>
                  <option value="fake_job">Fake Job Offer</option>
                  <option value="investment_scam">Investment / Crypto Scam</option>
                  <option value="shopping_scam">Online Shopping Fraud</option>
                  <option value="scam_phone">Suspicious Phone Number</option>
                  <option value="qr_scam">Malicious QR / UPI Trap</option>
                </Select>
              </div>
              <div>
                <Label htmlFor="target_indicator">Target Indicator (URL / Phone / Email)</Label>
                <Input id="target_indicator" placeholder="https://fake-login.example" {...register('target_indicator')} />
                {errors.target_indicator && (
                  <p className="mt-1 text-xs text-rose-400">{errors.target_indicator.message}</p>
                )}
              </div>
              <div>
                <Label htmlFor="description">Incident Description</Label>
                <Textarea id="description" rows={4} placeholder="Explain how the scam attempted to deceive you..." {...register('description')} />
                {errors.description && (
                  <p className="mt-1 text-xs text-rose-400">{errors.description.message}</p>
                )}
              </div>
              <div>
                <Label htmlFor="evidence_reference">Evidence Reference (Ticket / URL / Hash)</Label>
                <Input id="evidence_reference" placeholder="Optional reference ID or note" {...register('evidence_reference')} />
              </div>
              <Button type="submit" disabled={isSubmitting} className="w-full">
                <Send className="h-4 w-4" />
                {isSubmitting ? 'Submitting Report...' : 'Submit Threat Report'}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle>Submitted Reports ({reports.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {reports.length === 0 ? (
              <p className="text-xs text-slate-400">No threat reports submitted yet.</p>
            ) : (
              <div className="space-y-3">
                {reports.map((r) => (
                  <div
                    key={r.id}
                    className="rounded-lg border border-slate-800 bg-navy-950/70 p-3.5 space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-mono uppercase text-cyan-300">{r.threat_type}</span>
                      <Badge
                        className={
                          r.report_status === 'verified'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                            : r.report_status === 'rejected'
                              ? 'bg-rose-500/15 text-rose-300 border-rose-500/40'
                              : 'bg-amber-500/15 text-amber-300 border-amber-500/40'
                        }
                      >
                        {r.report_status}
                      </Badge>
                    </div>
                    <p className="text-xs font-mono text-white break-all">{r.target_indicator}</p>
                    <p className="text-xs text-slate-400">{r.description}</p>
                    <div className="flex justify-between text-[11px] text-slate-500 pt-1">
                      <span>Submitted: {formatDateTime(r.created_at)}</span>
                      {r.reviewer_notes && <span>Reviewer: {r.reviewer_notes}</span>}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
};
