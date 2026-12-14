import React, { useEffect, useState } from 'react';
import { Eye, Search, ShieldAlert } from 'lucide-react';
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
  Modal,
  Select,
} from '@/components/ui/primitives';
import { threatsApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { ThreatItem } from '@/types/api';

export const ThreatIntelligencePage: React.FC = () => {
  const [items, setItems] = useState<ThreatItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [indicatorType, setIndicatorType] = useState('');
  const [selected, setSelected] = useState<ThreatItem | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async (targetPage = page) => {
    setLoading(true);
    setError(null);
    try {
      const res = await threatsApi.list({
        page: targetPage,
        page_size: 15,
        search: search || undefined,
        indicator_type: indicatorType || undefined,
      });
      setItems(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load threat intelligence feed'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(page);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, indicatorType]);

  const inspectThreat = async (id: string) => {
    try {
      const detail = await threatsApi.getById(id);
      setSelected(detail);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch threat IOC details'));
    }
  };

  return (
    <AppShell
      title="Threat Intelligence Repository"
      subtitle="PostgreSQL IOC catalog correlated from external feeds and verified analyst investigations"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}

      <Card>
        <CardHeader>
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <CardTitle className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-cyan-400" />
              Indicators of Compromise ({total})
            </CardTitle>
            <div className="flex flex-wrap gap-2">
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search domain, URL, IP, phone..."
                className="w-56"
              />
              <Select
                value={indicatorType}
                onChange={(e) => {
                  setPage(1);
                  setIndicatorType(e.target.value);
                }}
                className="w-40"
              >
                <option value="">All Types</option>
                <option value="url">URL</option>
                <option value="domain">Domain</option>
                <option value="ip">IP Address</option>
                <option value="phone">Phone</option>
                <option value="email">Email</option>
              </Select>
              <Button
                size="sm"
                onClick={() => {
                  setPage(1);
                  void load(1);
                }}
              >
                <Search className="h-3.5 w-3.5" /> Filter
              </Button>
            </div>
          </div>
        </CardHeader>

        <CardContent>
          {loading ? (
            <p className="text-xs text-slate-400">Querying PostgreSQL threat intelligence...</p>
          ) : items.length === 0 ? (
            <p className="text-xs text-slate-400">No matching threat records found.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2.5 pr-3">Type</th>
                    <th className="py-2.5 pr-3">Indicator Value</th>
                    <th className="py-2.5 pr-3">Category</th>
                    <th className="py-2.5 pr-3">Source</th>
                    <th className="py-2.5 pr-3">Reputation</th>
                    <th className="py-2.5 pr-3">Verification</th>
                    <th className="py-2.5 pr-3">Last Updated</th>
                    <th className="py-2.5">Inspect</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {items.map((t) => (
                    <tr key={t.id}>
                      <td className="py-2.5 pr-3 font-mono uppercase text-cyan-300">{t.indicator_type}</td>
                      <td className="py-2.5 pr-3 font-mono text-white max-w-xs truncate">{t.indicator_value}</td>
                      <td className="py-2.5 pr-3 text-slate-300">{t.threat_category}</td>
                      <td className="py-2.5 pr-3 text-slate-400">{t.threat_source}</td>
                      <td className="py-2.5 pr-3">
                        <Badge
                          className={
                            t.reputation === 'malicious'
                              ? 'bg-rose-500/15 text-rose-300 border-rose-500/40'
                              : 'bg-amber-500/15 text-amber-300 border-amber-500/40'
                          }
                        >
                          {t.reputation}
                        </Badge>
                      </td>
                      <td className="py-2.5 pr-3 capitalize text-slate-200">{t.verification_status}</td>
                      <td className="py-2.5 pr-3 text-slate-400">{formatDateTime(t.last_updated)}</td>
                      <td className="py-2.5">
                        <Button size="sm" variant="ghost" onClick={() => void inspectThreat(t.id)}>
                          <Eye className="h-3.5 w-3.5" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
            <span>Page {page}</span>
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <Button
                size="sm"
                variant="secondary"
                disabled={page * 15 >= total}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      <Modal open={!!selected} onClose={() => setSelected(null)} title="Threat Indicator Intelligence">
        {selected && (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-lg bg-navy-950 border border-slate-800 p-3">
                <p className="text-slate-400">Indicator</p>
                <p className="font-mono text-white mt-1 break-all">{selected.indicator_value}</p>
              </div>
              <div className="rounded-lg bg-navy-950 border border-slate-800 p-3">
                <p className="text-slate-400">Severity / Reputation</p>
                <p className="text-rose-300 font-bold mt-1">
                  {selected.severity_score}/100 ({selected.reputation})
                </p>
              </div>
              <div className="rounded-lg bg-navy-950 border border-slate-800 p-3">
                <p className="text-slate-400">Source Attribution</p>
                <p className="text-slate-200 mt-1">{selected.threat_source}</p>
              </div>
              <div className="rounded-lg bg-navy-950 border border-slate-800 p-3">
                <p className="text-slate-400">First Seen</p>
                <p className="text-slate-200 mt-1">{formatDateTime(selected.first_seen)}</p>
              </div>
            </div>
            {selected.indicators && selected.indicators.length > 0 && (
              <div>
                <p className="font-semibold text-slate-300 mb-2">Correlated Attributes</p>
                <div className="space-y-1.5">
                  {selected.indicators.map((ind, i) => (
                    <div key={i} className="flex justify-between rounded border border-slate-800 bg-navy-950 px-3 py-2">
                      <span className="font-mono text-cyan-300">{ind.key}</span>
                      <span className="text-slate-200">{ind.value}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </AppShell>
  );
};
