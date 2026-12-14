import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Save, UserCheck } from 'lucide-react';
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
} from '@/components/ui/primitives';
import { useAuth } from '@/context/AuthContext';
import { authApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';

const profileSchema = z.object({
  full_name: z.string().min(2).max(120),
  current_password: z.string().optional(),
  new_password: z.string().optional(),
});

type ProfileForm = z.infer<typeof profileSchema>;

export const UserProfilePage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { isSubmitting },
  } = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    defaultValues: { full_name: user?.full_name || '' },
  });

  const onSubmit = async (values: ProfileForm) => {
    setError(null);
    setSuccess(null);
    try {
      await authApi.updateProfile({
        full_name: values.full_name,
        current_password: values.current_password || undefined,
        new_password: values.new_password || undefined,
      });
      await refreshProfile();
      setSuccess('Profile updated in PostgreSQL and queued for Excel synchronization.');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update profile'));
    }
  };

  return (
    <AppShell title="User Profile" subtitle="Account identity, security credentials, and assigned RBAC roles">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 max-w-5xl">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <UserCheck className="h-4 w-4 text-cyan-400" />
              Account Overview
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">User ID</span>
              <span className="font-mono text-slate-200">{user?.id}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">Email</span>
              <span className="text-white font-medium">{user?.email}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">Account Status</span>
              <Badge className="bg-emerald-500/15 text-emerald-300 border-emerald-500/30">
                {user?.account_status}
              </Badge>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">Roles</span>
              <div className="flex gap-1.5">
                {user?.roles.map((r) => (
                  <Badge key={r} className="bg-blue-500/15 text-blue-300 border-blue-500/30">
                    {r}
                  </Badge>
                ))}
              </div>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-slate-400">Member Since</span>
              <span className="text-slate-300">{formatDateTime(user?.created_at)}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Update Profile & Password</CardTitle>
          </CardHeader>
          <CardContent>
            {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
            {success && <AlertBox variant="success" className="mb-4">{success}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <Label htmlFor="full_name">Full Name</Label>
                <Input id="full_name" {...register('full_name')} />
              </div>
              <div>
                <Label htmlFor="current_password">Current Password (only to change password)</Label>
                <Input id="current_password" type="password" {...register('current_password')} />
              </div>
              <div>
                <Label htmlFor="new_password">New Password (optional)</Label>
                <Input id="new_password" type="password" {...register('new_password')} />
              </div>
              <Button type="submit" disabled={isSubmitting}>
                <Save className="h-4 w-4" />
                {isSubmitting ? 'Saving...' : 'Save Changes'}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
};
