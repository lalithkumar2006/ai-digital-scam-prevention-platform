import React, { useEffect, useState } from 'react';
import { Save, Settings } from 'lucide-react';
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
} from '@/components/ui/primitives';
import { useAuth } from '@/context/AuthContext';
import { adminApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { ApiIntegrationLogItem, SystemSettingItem } from '@/types/api';

export const SettingsPage: React.FC = () => {
  const { isAdmin } = useAuth();
  const [settings, setSettings] = useState<SystemSettingItem[]>([]);
  const [apiLogs, setApiLogs] = useState<ApiIntegrationLogItem[]>([]);
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    if (!isAdmin) return;
    Promise.all([adminApi.settings(), adminApi.integrationLogs({ page: 1, page_size: 20 })])
      .then(([s, l]) => {
        setSettings(s.settings);
        const initial: Record<string, string> = {};
        s.settings.forEach((item) => {
          initial[item.setting_key] = item.setting_value;
        });
        setEdits(initial);
        setApiLogs(l.items);
      })
      .catch((err) => setError(extractErrorMessage(err, 'Failed to load settings')));
  }, [isAdmin]);

  const handleSave = async (key: string) => {
    setError(null);
    setFeedback(null);
    try {
      const updated = await adminApi.updateSetting(key, edits[key] ?? '');
      setSettings((prev) => prev.map((s) => (s.setting_key === key ? updated : s)));
      setFeedback(`Updated setting '${key}' in PostgreSQL.`);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to save setting'));
    }
  };

  return (
    <AppShell
      title="Platform Settings & API Telemetry"
      subtitle="Configure risk thresholds, Excel sync intervals, and inspect outbound threat-intelligence API logs"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
      {feedback && <AlertBox variant="success" className="mb-4">{feedback}</AlertBox>}

      {!isAdmin ? (
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="h-4 w-4 text-cyan-400" />
              Security Preferences
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-slate-300 space-y-2">
            <p>Global system thresholds and external API integrations are managed by platform administrators.</p>
            <p className="text-slate-400">
              You can update your full name and password on the User Profile page.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Settings className="h-4 w-4 text-cyan-400" />
                System Configuration (PostgreSQL `system_settings`)
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {settings.map((s) => (
                <div
                  key={s.id}
                  className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-slate-800 pb-3"
                >
                  <div className="md:w-1/2">
                    <p className="font-mono text-xs text-cyan-300">{s.setting_key}</p>
                    <p className="text-[11px] text-slate-400">{s.description}</p>
                  </div>
                  <div className="flex items-center gap-2 md:w-1/2">
                    <Input
                      value={edits[s.setting_key] ?? ''}
                      onChange={(e) =>
                        setEdits((prev) => ({ ...prev, [s.setting_key]: e.target.value }))
                      }
                      disabled={s.is_secret}
                    />
                    <Button size="sm" onClick={() => void handleSave(s.setting_key)} disabled={s.is_secret}>
                      <Save className="h-3.5 w-3.5" /> Save
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>External API Integration Logs ({apiLogs.length})</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2 pr-3">Provider</th>
                    <th className="py-2 pr-3">Request Type</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2 pr-3">HTTP</th>
                    <th className="py-2 pr-3">Latency</th>
                    <th className="py-2 pr-3">Error Details</th>
                    <th className="py-2">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {apiLogs.map((l) => (
                    <tr key={l.id}>
                      <td className="py-2 pr-3 font-medium text-white">{l.provider}</td>
                      <td className="py-2 pr-3 font-mono text-cyan-300">{l.request_type}</td>
                      <td className="py-2 pr-3">
                        <Badge className="bg-slate-800 text-slate-200 border-slate-700">
                          {l.response_status}
                        </Badge>
                      </td>
                      <td className="py-2 pr-3">{l.http_status ?? '—'}</td>
                      <td className="py-2 pr-3">{l.latency_ms ? `${l.latency_ms} ms` : '—'}</td>
                      <td className="py-2 pr-3 text-slate-400 max-w-xs truncate">{l.error_details || '—'}</td>
                      <td className="py-2 text-slate-400">{formatDateTime(l.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
};
