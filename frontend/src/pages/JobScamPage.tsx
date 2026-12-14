import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Briefcase, Search } from 'lucide-react';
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

const jobSchema = z.object({
  job_title: z.string().min(2, 'Job title is required').max(200),
  company_name: z.string().min(2, 'Company name is required').max(200),
  recruiter_email: z.string().optional(),
  salary_offered: z.string().max(120).optional(),
  description: z.string().min(15, 'Provide job posting details (minimum 15 characters)').max(10000),
  requests_payment: z.boolean().optional(),
});

type JobForm = z.infer<typeof jobSchema>;

export const JobScamPage: React.FC = () => {
  const [report, setReport] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<JobForm>({ resolver: zodResolver(jobSchema), defaultValues: { requests_payment: false } });

  const onSubmit = async (values: JobForm) => {
    setError(null);
    try {
      const res = await scansApi.scanJob(values);
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'Job scam scan failed'));
    }
  };

  return (
    <AppShell
      title="Fake Job Offer Detection"
      subtitle="Identify advance-fee employment scams, fake recruiter impersonation, and fraudulent remote work lures"
    >
      <div className="space-y-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Briefcase className="h-4 w-4 text-emerald-400" />
              Job Offer Screening Form
            </CardTitle>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="job_title">Job Title</Label>
                  <Input id="job_title" placeholder="Remote Data Entry Specialist" {...register('job_title')} />
                  {errors.job_title && (
                    <p className="mt-1 text-xs text-rose-400">{errors.job_title.message}</p>
                  )}
                </div>
                <div>
                  <Label htmlFor="company_name">Claimed Company Name</Label>
                  <Input id="company_name" placeholder="Global Tech Holdings" {...register('company_name')} />
                  {errors.company_name && (
                    <p className="mt-1 text-xs text-rose-400">{errors.company_name.message}</p>
                  )}
                </div>
                <div>
                  <Label htmlFor="recruiter_email">Recruiter Email / Contact</Label>
                  <Input
                    id="recruiter_email"
                    placeholder="hr.hiring.manager99@gmail.com"
                    {...register('recruiter_email')}
                  />
                </div>
                <div>
                  <Label htmlFor="salary_offered">Advertised Compensation</Label>
                  <Input id="salary_offered" placeholder="$65/hour no experience needed" {...register('salary_offered')} />
                </div>
              </div>

              <div>
                <Label htmlFor="description">Offer Description / Interview Message</Label>
                <Textarea
                  id="description"
                  rows={5}
                  placeholder="Congratulations! You are selected without an interview. Pay refundable registration fee for laptop shipping..."
                  {...register('description')}
                />
                {errors.description && (
                  <p className="mt-1 text-xs text-rose-400">{errors.description.message}</p>
                )}
              </div>

              <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  className="rounded border-slate-700 bg-navy-950 text-cyan-500"
                  {...register('requests_payment')}
                />
                The recruiter asks for upfront fees, security deposits, training payment, or bank/crypto transfers.
              </label>

              <Button type="submit" disabled={isSubmitting}>
                <Search className="h-4 w-4" />
                {isSubmitting ? 'Evaluating Job Offer...' : 'Analyze Job Offer'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {report && <ScanReportCard report={report} />}
      </div>
    </AppShell>
  );
};
