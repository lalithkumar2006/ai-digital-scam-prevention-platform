import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { MessageSquareWarning, Search } from 'lucide-react';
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
  Textarea,
} from '@/components/ui/primitives';
import { scansApi } from '@/services/api';
import { extractErrorMessage } from '@/lib/utils';
import type { ScanReport } from '@/types/api';

const smsSchema = z.object({
  sender: z.string().max(120).optional(),
  message: z.string().min(5, 'Paste the SMS content (minimum 5 characters)').max(3000),
});

type SmsForm = z.infer<typeof smsSchema>;

export const SmsAnalysisPage: React.FC = () => {
  const [report, setReport] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SmsForm>({ resolver: zodResolver(smsSchema) });

  const onSubmit = async (values: SmsForm) => {
    setError(null);
    try {
      const res = await scansApi.scanMessage(values);
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'SMS analysis failed'));
    }
  };

  return (
    <AppShell
      title="SMS Scam & Smishing Analysis"
      subtitle="Detect fraudulent bank alerts, fake KYC suspension threats, lottery scams, and embedded phishing URLs"
    >
      <div className="space-y-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MessageSquareWarning className="h-4 w-4 text-blue-400" />
              Analyze SMS / Text Message
            </CardTitle>
            <CardDescription>
              Sensitive personal tokens (OTPs, account digits) are masked automatically before persistence.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <Label htmlFor="sender">Sender ID or Number (Optional)</Label>
                <Input id="sender" placeholder="e.g. +1-555-0192 or VK-BNKMSG" {...register('sender')} />
              </div>
              <div>
                <Label htmlFor="message">SMS Message Text</Label>
                <Textarea
                  id="message"
                  rows={5}
                  placeholder="URGENT: Your bank account KYC expires in 2 hours. Verify immediately at http://..."
                  {...register('message')}
                />
                {errors.message && <p className="mt-1 text-xs text-rose-400">{errors.message.message}</p>}
              </div>
              <Button type="submit" disabled={isSubmitting}>
                <Search className="h-4 w-4" />
                {isSubmitting ? 'Scanning Message...' : 'Analyze SMS'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {report && <ScanReportCard report={report} />}
      </div>
    </AppShell>
  );
};
