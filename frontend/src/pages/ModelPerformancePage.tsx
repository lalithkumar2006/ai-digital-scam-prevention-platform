import React, { useEffect, useState } from 'react';
import { Cpu } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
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
import { adminApi } from '@/services/api';
import { extractErrorMessage, formatDateTime } from '@/lib/utils';
import type { ModelEvaluationItem } from '@/types/api';

export const ModelPerformancePage: React.FC = () => {
  const [models, setModels] = useState<ModelEvaluationItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = async () => {
    try {
      const res = await adminApi.models();
      setModels(res.models);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load ML evaluation metrics'));
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const activate = async (id: string) => {
    setError(null);
    setFeedback(null);
    try {
      await adminApi.activateModel(id);
      setFeedback('Active ML model version updated.');
      await load();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to switch active model'));
    }
  };

  const chartData = models.map((m) => ({
    label: `${m.domain}:${m.model_name}`,
    Accuracy: Number((m.accuracy * 100).toFixed(2)),
    F1: Number((m.f1_score * 100).toFixed(2)),
    ROC_AUC: Number((m.roc_auc * 100).toFixed(2)),
  }));

  return (
    <AppShell
      title="ML Model Performance & Benchmarks"
      subtitle="Real computed evaluation metrics across Logistic Regression, Random Forest, and XGBoost pipelines"
    >
      {error && <AlertBox variant="error" className="mb-4">{error}</AlertBox>}
      {feedback && <AlertBox variant="success" className="mb-4">{feedback}</AlertBox>}

      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-cyan-400" />
              Accuracy, F1 & ROC-AUC Comparison (%)
            </CardTitle>
          </CardHeader>
          <CardContent className="h-80">
            {chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="label" stroke="#94a3b8" fontSize={10} angle={-15} textAnchor="end" height={60} />
                  <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#0A1226', borderColor: '#1e293b', fontSize: 12 }} />
                  <Legend />
                  <Bar dataKey="Accuracy" fill="#3B82F6" />
                  <Bar dataKey="F1" fill="#06B6D4" />
                  <Bar dataKey="ROC_AUC" fill="#10B981" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-xs text-slate-400">No trained model evaluations stored in PostgreSQL yet.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Evaluated Model Versions ({models.length})</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2 pr-3">Domain</th>
                    <th className="py-2 pr-3">Algorithm</th>
                    <th className="py-2 pr-3">Dataset (N)</th>
                    <th className="py-2 pr-3">Acc</th>
                    <th className="py-2 pr-3">Prec</th>
                    <th className="py-2 pr-3">Recall</th>
                    <th className="py-2 pr-3">F1</th>
                    <th className="py-2 pr-3">ROC-AUC</th>
                    <th className="py-2 pr-3">PR-AUC</th>
                    <th className="py-2 pr-3">Evaluated</th>
                    <th className="py-2">State</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {models.map((m) => (
                    <tr key={m.id}>
                      <td className="py-2.5 pr-3 uppercase font-mono text-cyan-300">{m.domain}</td>
                      <td className="py-2.5 pr-3 font-medium text-white">
                        {m.model_name} <span className="text-slate-500">({m.version_tag})</span>
                      </td>
                      <td className="py-2.5 pr-3 text-slate-300">
                        {m.dataset_name} ({m.sample_count})
                      </td>
                      <td className="py-2.5 pr-3">{(m.accuracy * 100).toFixed(1)}%</td>
                      <td className="py-2.5 pr-3">{(m.precision_score * 100).toFixed(1)}%</td>
                      <td className="py-2.5 pr-3">{(m.recall_score * 100).toFixed(1)}%</td>
                      <td className="py-2.5 pr-3 font-semibold text-cyan-300">{(m.f1_score * 100).toFixed(1)}%</td>
                      <td className="py-2.5 pr-3">{(m.roc_auc * 100).toFixed(1)}%</td>
                      <td className="py-2.5 pr-3">{(m.pr_auc * 100).toFixed(1)}%</td>
                      <td className="py-2.5 pr-3 text-slate-400">{formatDateTime(m.evaluated_at)}</td>
                      <td className="py-2.5">
                        {m.is_active ? (
                          <Badge className="bg-emerald-500/15 text-emerald-300 border-emerald-500/40">Active</Badge>
                        ) : (
                          <Button size="sm" variant="secondary" onClick={() => void activate(m.id)}>
                            Activate
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
};
