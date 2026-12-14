import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Mail, Search } from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import { ScanReportCard } from '@/components/scanners/ScanReportCard';
import {
  AlertBox,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Textarea,
} from '@/components/ui/primitives';
import { scansApi } from '@/services/api';
import { extractErrorMessage } from '@/lib/utils';
import type { ScanReport } from '@/types/api';

const emailSchema = z.object({
  sender_email: z.string().email('Enter a valid sender email address'),
  subject: z.string().min(2, 'Enter the email subject').max(300),
  body: z.string().min(10, 'Paste the email body (minimum 10 characters)').max(15000),
  headers: z.string().max(5000).optional(),
});

type EmailForm = z.infer<typeof emailSchema>;

export const EmailAnalysisPage: React.FC = () => {
  const [report, setReport] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<EmailForm>({ resolver: zodResolver(emailSchema) });

  const onSubmit = async (values: EmailForm) => {
    setError(null);
    try {
      const res = await scansApi.scanEmail(values);
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'Email phishing analysis failed'));
    }
  };

  return (
    <AppShell
      title="Email Phishing Detection"
      subtitle="Inspect email subjects, sender domain alignment, header anomalies, and social engineering lures"
    >
      <div className="space-y-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Mail className="h-4 w-4 text-cyan-400" />
              Email Content & Header Inspector
            </CardTitle>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="sender_email">Sender Email</Label>
                  <Input
                    id="sender_email"
                    placeholder="security-notice@paypa1-support.com"
                    {...register('sender_email')}
                  />
                  {errors.sender_email && (
                    <p className="mt-1 text-xs text-rose-400">{errors.sender_email.message}</p>
                  )}
                </div>
                <div>
                  <Label htmlFor="subject">Subject Line</Label>
                  <Input
                    id="subject"
                    placeholder="Action Required: Unauthorized login detected"
                    {...register('subject')}
                  />
                  {errors.subject && (
                    <p className="mt-1 text-xs text-rose-400">{errors.subject.message}</p>
                  )}
                </div>
              </div>

              <div>
                <Label htmlFor="body">Email Body</Label>
                <Textarea
                  id="body"
                  rows={6}
                  placeholder="Paste the email text including any embedded links or instructions..."
                  {...register('body')}
                />
                {errors.body && <p className="mt-1 text-xs text-rose-400">{errors.body.message}</p>}
              </div>

              <div>
                <Label htmlFor="headers">Raw Email Headers (Optional — SPF/DKIM/DMARC clues)</Label>
                <Textarea
                  id="headers"
                  rows={3}
                  placeholder="Authentication-Results: spf=fail ..."
                  {...register('headers')}
                />
              </div>

              <Button type="submit" disabled={isSubmitting}>
                <Search className="h-4 w-4" />
                {isSubmitting ? 'Evaluating Phishing Signals...' : 'Analyze Email'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {report && <ScanReportCard report={report} />}
      </div>
    </AppShell>
  );
};
