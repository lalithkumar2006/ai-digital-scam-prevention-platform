import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Search, TrendingUp } from 'lucide-react';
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

const investmentSchema = z.object({
  platform_name: z.string().min(2, 'Platform or scheme name is required').max(200),
  promised_return: z.string().min(2, 'Enter the promised ROI or return claim').max(200),
  contact_channel: z.string().max(120).optional(),
  url: z.string().max(1024).optional(),
  pitch_text: z.string().min(10, 'Paste the investment pitch or message').max(10000),
});

type InvestmentForm = z.infer<typeof investmentSchema>;

export const InvestmentScamPage: React.FC = () => {
  const [report, setReport] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<InvestmentForm>({ resolver: zodResolver(investmentSchema) });

  const onSubmit = async (values: InvestmentForm) => {
    setError(null);
    try {
      const res = await scansApi.scanInvestment(values);
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'Investment analysis failed'));
    }
  };

  return (
    <AppShell
      title="Investment Scam Analysis"
      subtitle="Detect guaranteed-return Ponzi traps, fake AI crypto bots, and unlicensed trading schemes"
    >
      <div className="space-y-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-amber-400" />
              Investment Pitch & Platform Inspector
            </CardTitle>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="platform_name">Platform / Group Name</Label>
                  <Input id="platform_name" placeholder="QuantumFX VIP Trading" {...register('platform_name')} />
                  {errors.platform_name && (
                    <p className="mt-1 text-xs text-rose-400">{errors.platform_name.message}</p>
                  )}
                </div>
                <div>
                  <Label htmlFor="promised_return">Promised Returns</Label>
                  <Input id="promised_return" placeholder="Guaranteed 25% weekly profit" {...register('promised_return')} />
                  {errors.promised_return && (
                    <p className="mt-1 text-xs text-rose-400">{errors.promised_return.message}</p>
                  )}
                </div>
                <div>
                  <Label htmlFor="contact_channel">Contact Channel (Optional)</Label>
                  <Input id="contact_channel" placeholder="Telegram / WhatsApp VIP group" {...register('contact_channel')} />
                </div>
                <div>
                  <Label htmlFor="url">Associated URL (Optional)</Label>
                  <Input id="url" placeholder="https://vip-crypto-returns.example" {...register('url')} />
                </div>
              </div>

              <div>
                <Label htmlFor="pitch_text">Investment Pitch / Offer Text</Label>
                <Textarea
                  id="pitch_text"
                  rows={5}
                  placeholder="Zero risk AI arbitrage. Deposit $500 USDT today and withdraw $2,500 in 48 hours..."
                  {...register('pitch_text')}
                />
                {errors.pitch_text && (
                  <p className="mt-1 text-xs text-rose-400">{errors.pitch_text.message}</p>
                )}
              </div>

              <Button type="submit" disabled={isSubmitting}>
                <Search className="h-4 w-4" />
                {isSubmitting ? 'Analyzing Investment Signals...' : 'Analyze Investment'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {report && <ScanReportCard report={report} />}
      </div>
    </AppShell>
  );
};
