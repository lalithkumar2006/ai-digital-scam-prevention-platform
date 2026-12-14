import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Search, ShoppingBag } from 'lucide-react';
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

const shoppingSchema = z.object({
  store_name: z.string().min(2, 'Store name is required').max(200),
  store_url: z.string().max(1024).optional(),
  listed_price: z.string().max(100).optional(),
  payment_methods: z.string().max(250).optional(),
  product_description: z.string().min(10, 'Describe the product or storefront listing').max(6000),
});

type ShoppingForm = z.infer<typeof shoppingSchema>;

export const ShoppingScamPage: React.FC = () => {
  const [report, setReport] = useState<ScanReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ShoppingForm>({ resolver: zodResolver(shoppingSchema) });

  const onSubmit = async (values: ShoppingForm) => {
    setError(null);
    try {
      const res = await scansApi.scanShopping(values);
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'Shopping scam check failed'));
    }
  };

  return (
    <AppShell
      title="Online Shopping Scam Detection"
      subtitle="Evaluate suspicious e-commerce listings, counterfeit storefronts, and non-reversible payment demands"
    >
      <div className="space-y-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShoppingBag className="h-4 w-4 text-rose-400" />
              Storefront & Listing Inspector
            </CardTitle>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="store_name">Storefront / Seller Name</Label>
                  <Input id="store_name" placeholder="MegaOutlet Clearance Deals" {...register('store_name')} />
                  {errors.store_name && (
                    <p className="mt-1 text-xs text-rose-400">{errors.store_name.message}</p>
                  )}
                </div>
                <div>
                  <Label htmlFor="store_url">Store URL (Optional)</Label>
                  <Input id="store_url" placeholder="https://90off-brandstore.shop" {...register('store_url')} />
                </div>
                <div>
                  <Label htmlFor="listed_price">Listed Price / Discount Claim</Label>
                  <Input id="listed_price" placeholder="$49 for $1,200 smartphone (95% off)" {...register('listed_price')} />
                </div>
                <div>
                  <Label htmlFor="payment_methods">Accepted Payment Methods</Label>
                  <Input id="payment_methods" placeholder="Crypto / Wire Transfer / Zelle only" {...register('payment_methods')} />
                </div>
              </div>

              <div>
                <Label htmlFor="product_description">Listing Details & Checkout Behavior</Label>
                <Textarea
                  id="product_description"
                  rows={4}
                  placeholder="Flash sale ends in 5 minutes. No credit card checkout, bank transfer only..."
                  {...register('product_description')}
                />
                {errors.product_description && (
                  <p className="mt-1 text-xs text-rose-400">{errors.product_description.message}</p>
                )}
              </div>

              <Button type="submit" disabled={isSubmitting}>
                <Search className="h-4 w-4" />
                {isSubmitting ? 'Analyzing Storefront...' : 'Analyze Storefront'}
              </Button>
            </form>
          </CardContent>
        </Card>

        {report && <ScanReportCard report={report} />}
      </div>
    </AppShell>
  );
};
