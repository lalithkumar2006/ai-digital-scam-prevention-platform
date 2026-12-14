import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Phone, Search } from 'lucide-react';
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

const phoneSchema = z.object({
  phone_number: z.string().min(6, 'Enter a valid phone number').max(30),
  country_code: z.string().max(10).optional(),
  context: z.string().max(500).optional(),
});

type PhoneForm = z.infer<typeof phoneSchema>;

export const PhoneScamPage: React.FC = () => {
  const [report, setReport] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<PhoneForm>({ resolver: zodResolver(phoneSchema) });

  const onSubmit = async (values: PhoneForm) => {
    setError(null);
    try {
      const res = await scansApi.scanPhone(values);
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'Phone analysis failed'));
    }
  };

  return (
    <AppShell
      title="Suspicious Phone Number Analysis"
      subtitle="Evaluate caller patterns, high-risk country/VoIP prefixes, impersonation context, and threat intelligence matches"
    >
      <div className="space-y-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Phone className="h-4 w-4 text-blue-400" />
              Check Phone Number Reputation
            </CardTitle>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="md:col-span-2">
                  <Label htmlFor="phone_number">Phone Number</Label>
                  <Input id="phone_number" placeholder="+1-800-555-0199" {...register('phone_number')} />
                  {errors.phone_number && (
                    <p className="mt-1 text-xs text-rose-400">{errors.phone_number.message}</p>
                  )}
                </div>
                <div>
                  <Label htmlFor="country_code">Country Code (Optional)</Label>
                  <Input id="country_code" placeholder="+1 / +91" {...register('country_code')} />
                </div>
              </div>
              <div>
                <Label htmlFor="context">Call / Message Context (Optional)</Label>
                <Textarea
                  id="context"
                  rows={3}
                  placeholder="Caller claimed to be customs officer demanding immediate gift card / UPI payment..."
                  {...register('context')}
                />
              </div>
              <Button type="submit" disabled={isSubmitting}>
                <Search className="h-4 w-4" />
                {isSubmitting ? 'Inspecting Number...' : 'Analyze Phone Number'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {report && <ScanReportCard report={report} />}
      </div>
    </AppShell>
  );
};
