import React, { useEffect, useState } from 'react';
import { Users } from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import {
  AlertBox,
  Badge,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Select,
} from '@/components/ui/primitives';
import { adminApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { User } from '@/types/api';

export const UserManagementPage: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [search, setSearch] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = async () => {
    try {
      const res = await adminApi.users({ page: 1, page_size: 50, search: search || undefined });
      setUsers(res.items);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load users'));
    }
  };

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const changeStatus = async (userId: string, account_status: string) => {
    setError(null);
    setFeedback(null);
    try {
      const updated = await adminApi.updateUserStatus(userId, account_status);
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
      setFeedback(`Updated status for ${updated.email} -> ${account_status} (synced to Excel outbox).`);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update account status'));
    }
  };

  const changeRole = async (userId: string, role_name: string) => {
    setError(null);
    setFeedback(null);
    try {
      const updated = await adminApi.updateUserRole(userId, role_name);
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
      setFeedback(`Assigned role '${role_name}' to ${updated.email}.`);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update user role'));
    }
  };

  return (
    <AppShell
      title="User & Role Management"
      subtitle="Manage RBAC assignments and account statuses across PostgreSQL and synchronized Excel sheets"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
      {feedback && <AlertBox variant="success" className="mb-4">{feedback}</AlertBox>}

      <Card>
        <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <CardTitle className="flex items-center gap-2">
            <Users className="h-4 w-4 text-cyan-400" />
            Platform Users ({users.length})
          </CardTitle>
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && void load()}
            placeholder="Search name or email (Enter)"
            className="w-64"
          />
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2.5 pr-3">Full Name</th>
                  <th className="py-2.5 pr-3">Email</th>
                  <th className="py-2.5 pr-3">Role</th>
                  <th className="py-2.5 pr-3">Account Status</th>
                  <th className="py-2.5 pr-3">Created</th>
                  <th className="py-2.5">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2.5 pr-3 font-medium text-white">{u.full_name}</td>
                    <td className="py-2.5 pr-3 font-mono text-slate-300">{u.email}</td>
                    <td className="py-2.5 pr-3">
                      <Select
                        value={u.roles[0] || 'user'}
                        onChange={(e) => void changeRole(u.id, e.target.value)}
                        className="h-8 w-28 text-xs"
                      >
                        <option value="user">user</option>
                        <option value="analyst">analyst</option>
                        <option value="admin">admin</option>
                      </Select>
                    </td>
                    <td className="py-2.5 pr-3">
                      <div className="flex items-center gap-2">
                        <Select
                          value={u.account_status}
                          onChange={(e) => void changeStatus(u.id, e.target.value)}
                          className="h-8 w-32 text-xs"
                        >
                          <option value="active">active</option>
                          <option value="suspended">suspended</option>
                          <option value="pending">pending</option>
                          <option value="locked">locked</option>
                        </Select>
                        <Badge
                          className={
                            u.account_status === 'active'
                              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                              : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                          }
                        >
                          {u.account_status}
                        </Badge>
                      </div>
                    </td>
                    <td className="py-2.5 pr-3 text-slate-400">{formatDateTime(u.created_at)}</td>
                    <td className="py-2.5 text-slate-400">{formatDateTime(u.updated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </AppShell>
  );
};
