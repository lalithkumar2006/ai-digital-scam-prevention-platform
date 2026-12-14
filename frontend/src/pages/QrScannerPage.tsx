import React, { useState } from 'react';
import { QrCode, Upload } from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import { ScanReportCard } from '@/components/scanners/ScanReportCard';
import {
  AlertBox,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
} from '@/components/ui/primitives';
import { scansApi } from '@/services/api';
import { extractErrorMessage } from '@/lib/utils';
import type { ScanReport } from '@/types/api';

export const QrScannerPage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [manualPayload, setManualPayload] = useState('');
  const [report, setReport] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!file && !manualPayload.trim()) {
      setError('Upload a QR code image or paste a decoded QR payload string.');
      return;
    }

    const formData = new FormData();
    if (file) formData.append('file', file);
    if (manualPayload.trim()) formData.append('payload_text', manualPayload.trim());

    setSubmitting(true);
    try {
      const res = await scansApi.scanQr(formData);
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'QR code inspection failed'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell
      title="QR Code Destination Analysis"
      subtitle="Decode QR images safely server-side and evaluate destination URLs, UPI payment traps, or phishing payloads"
    >
      <div className="space-y-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <QrCode className="h-4 w-4 text-cyan-400" />
              Upload QR Image or Enter Payload
            </CardTitle>
            <CardDescription>
              Never scan unknown QR codes directly with your phone camera before inspecting the destination.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            <form onSubmit={handleScan} className="space-y-4">
              <div>
                <Label htmlFor="qr_file">QR Image File (PNG / JPG / WEBP)</Label>
                <div className="flex items-center gap-3 rounded-lg border border-dashed border-slate-700 bg-navy-950/70 p-4">
                  <Upload className="h-5 w-5 text-cyan-400 shrink-0" />
                  <input
                    id="qr_file"
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => setFile(e.target.files?.[0] || null)}
                    className="text-xs text-slate-300 file:mr-4 file:rounded-md file:border-0 file:bg-cyan-500/20 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-cyan-300 hover:file:bg-cyan-500/30"
                  />
                </div>
              </div>

              <div>
                <Label htmlFor="payload">Or Paste Decoded QR Payload Directly</Label>
                <Input
                  id="payload"
                  value={manualPayload}
                  onChange={(e) => setManualPayload(e.target.value)}
                  placeholder="https://... or upi://pay?pa=..."
                />
              </div>

              <Button type="submit" disabled={submitting}>
                <QrCode className="h-4 w-4" />
                {submitting ? 'Decoding & Inspecting Destination...' : 'Scan QR Destination'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {report && <ScanReportCard report={report} />}
      </div>
    </AppShell>
  );
};
