import React, { useEffect, useState } from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import {
  AlertBox,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/primitives';
import { notificationsApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { NotificationItem } from '@/types/api';

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await notificationsApi.list({ page: 1, page_size: 50 });
      setItems(res.items);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch notifications'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const markRead = async (id: string) => {
    try {
      await notificationsApi.markRead(id);
      setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to update notification'));
    }
  };

  const markAllRead = async () => {
    try {
      await notificationsApi.markAllRead();
      setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to mark all read'));
    }
  };

  return (
    <AppShell
      title="Security Alerts & Notifications"
      subtitle="Real-time alerts from high-risk detections, threat report reviews, and Excel sync monitors"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}

      <Card className="max-w-4xl">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Bell className="h-4 w-4 text-cyan-400" />
            Notifications
          </CardTitle>
          <Button size="sm" variant="secondary" onClick={() => void markAllRead()}>
            <CheckCheck className="h-3.5 w-3.5" /> Mark All Read
          </Button>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-xs text-slate-400">Loading alerts...</p>
          ) : items.length === 0 ? (
            <p className="text-xs text-slate-400">No security notifications at this time.</p>
          ) : (
            <div className="space-y-3">
              {items.map((n) => (
                <div
                  key={n.id}
                  className={`rounded-lg border p-4 flex items-start justify-between gap-4 ${
                    n.is_read
                      ? 'border-slate-800 bg-navy-950/50 opacity-80'
                      : 'border-cyan-500/40 bg-cyan-500/5'
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <Badge className="bg-blue-500/15 text-blue-300 border-blue-500/30">
                        {n.notification_type}
                      </Badge>
                      <h4 className="text-sm font-semibold text-white">{n.title}</h4>
                    </div>
                    <p className="text-xs text-slate-300">{n.message}</p>
                    <p className="text-[11px] text-slate-500">{formatDateTime(n.created_at)}</p>
                  </div>
                  {!n.is_read && (
                    <Button size="sm" variant="outline" onClick={() => void markRead(n.id)}>
                      Mark Read
                    </Button>
                  )}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </AppShell>
  );
};
