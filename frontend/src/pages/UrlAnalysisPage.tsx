import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Globe, Search } from 'lucide-react';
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

const urlSchema = z.object({
  url: z.string().min(4, 'Enter a full URL or domain (e.g. https://example.com)').max(2048),
  context: z.string().max(500).optional(),
});

type UrlForm = z.infer<typeof urlSchema>;

export const UrlAnalysisPage: React.FC = () => {
  const [report, setReport] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<UrlForm>({ resolver: zodResolver(urlSchema) });

  const onSubmit = async (values: UrlForm) => {
    setError(null);
    try {
      const res = await scansApi.scanUrl(values);
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'URL scan failed'));
    }
  };

  return (
    <AppShell
      title="URL & Phishing Website Analysis"
      subtitle="Analyze URLs with ML lexical/TF-IDF models, SHAP explainability, and multi-feed Threat Intelligence"
    >
      <div className="space-y-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Globe className="h-4 w-4 text-cyan-400" />
              Submit URL for Threat Inspection
            </CardTitle>
            <CardDescription>
              Checked against Google Safe Browsing, URLhaus, PhishTank, OpenPhish, VirusTotal, AbuseIPDB, and CERT-In.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <Label htmlFor="url">Target URL</Label>
                <Input
                  id="url"
                  placeholder="https://suspicious-login-verify.example.com/auth"
                  {...register('url')}
                />
                {errors.url && <p className="mt-1 text-xs text-rose-400">{errors.url.message}</p>}
              </div>
              <div>
                <Label htmlFor="context">Context (Optional)</Label>
                <Input
                  id="context"
                  placeholder="Where did you receive this link? (e.g. SMS from bank)"
                  {...register('context')}
                />
              </div>
              <Button type="submit" disabled={isSubmitting}>
                <Search className="h-4 w-4" />
                {isSubmitting ? 'Analyzing URL & Threat Feeds...' : 'Analyze URL'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {report && <ScanReportCard report={report} />}
      </div>
    </AppShell>
  );
};
