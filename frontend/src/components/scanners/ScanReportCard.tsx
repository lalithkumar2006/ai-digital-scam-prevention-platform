import React from 'react';
import { motion } from 'framer-motion';
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Globe2,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertBox, Badge, Card, CardContent, CardHeader, CardTitle } from '@/components/ui/primitives';
import { formatDateTime, getClassificationTheme } from '@/lib/utils';
import type { ScanReport } from '@/types/api';

export const ScanReportCard: React.FC<{ report: ScanReport }> = ({ report }) => {
  const theme = getClassificationTheme(report.classification);
  const clampedScore = Math.max(0, Math.min(100, Math.round(report.risk_score)));
  const circumference = 2 * Math.PI * 44;
  const strokeDashoffset = circumference - (clampedScore / 100) * circumference;

  const xaiData = (report.explainability_factors || []).slice(0, 8).map((f) => ({
    name: f.feature.length > 26 ? `${f.feature.slice(0, 24)}…` : f.feature,
    impact: Number(f.impact.toFixed(3)),
    direction: f.direction,
    method: f.method,
    description: f.description,
  }));

  const ClassIcon =
    report.classification === 'Malicious'
      ? AlertOctagon
      : report.classification === 'Suspicious'
        ? AlertTriangle
        : ShieldCheck;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="space-y-5"
    >
      <Card className={theme.glow}>
        <CardContent className="p-6">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-3 flex flex-col items-center justify-center border-b lg:border-b-0 lg:border-r border-slate-800 pb-4 lg:pb-0">
              <div className="relative h-28 w-28 flex items-center justify-center">
                <svg className="h-28 w-28 -rotate-90" viewBox="0 0 100 100">
                  <circle
                    cx="50"
                    cy="50"
                    r="44"
                    fill="none"
                    stroke="rgba(30,41,59,0.9)"
                    strokeWidth="8"
                  />
                  <circle
                    cx="50"
                    cy="50"
                    r="44"
                    fill="none"
                    className={theme.ring}
                    strokeWidth="8"
                    strokeLinecap="round"
                    strokeDasharray={circumference}
                    strokeDashoffset={strokeDashoffset}
                  />
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-2xl font-extrabold text-white">{clampedScore}</span>
                  <span className="text-[10px] font-mono uppercase text-slate-400">Risk / 100</span>
                </div>
              </div>
              <Badge className={`mt-3 ${theme.badge}`}>
                <ClassIcon className="h-3.5 w-3.5" />
                {report.classification}
              </Badge>
            </div>

            <div className="lg:col-span-9 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-[11px] font-mono uppercase tracking-wider text-cyan-400">
                    Scan ID: {report.scan_id}
                  </p>
                  <h2 className="text-lg font-bold text-white capitalize">
                    {report.input_category} Threat Assessment — {report.threat_category}
                  </h2>
                </div>
                <span className="text-xs text-slate-400 font-mono">
                  {formatDateTime(report.scan_timestamp)}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3">
                  <p className="text-slate-400">Submitted Content (Masked)</p>
                  <p className="mt-1 font-mono text-slate-100 break-all">{report.submitted_content}</p>
                </div>
                <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3">
                  <p className="text-slate-400">Model Confidence</p>
                  <p className="mt-1 text-base font-bold text-cyan-300">
                    {(report.model_confidence * 100).toFixed(1)}%
                  </p>
                </div>
                <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3">
                  <p className="text-slate-400">Active Pipeline</p>
                  <p className="mt-1 font-mono text-slate-200">{report.model_version}</p>
                </div>
              </div>

              <AlertBox variant={report.classification === 'Safe' ? 'info' : 'warning'}>
                {report.safety_disclaimer}
              </AlertBox>
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-cyan-400" />
              Explainable AI (SHAP & LIME Attribution)
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-slate-300 leading-relaxed">{report.ai_explanation}</p>
            {xaiData.length > 0 ? (
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={xaiData} layout="vertical" margin={{ left: 20, right: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                    <YAxis dataKey="name" type="category" width={140} stroke="#cbd5e1" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#0A1226',
                        borderColor: '#1e293b',
                        color: '#f8fafc',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="impact" radius={[0, 4, 4, 0]}>
                      {xaiData.map((entry, idx) => (
                        <Cell
                          key={idx}
                          fill={entry.direction === 'risk_increasing' ? '#F43F5E' : '#10B981'}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-xs text-slate-500">No feature attribution vectors available.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-amber-400" />
              Suspicious Indicators & Recommended Actions
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Detected Risk Signals
              </p>
              {report.suspicious_indicators.length > 0 ? (
                <ul className="space-y-1.5">
                  {report.suspicious_indicators.map((ind, i) => (
                    <li
                      key={i}
                      className="flex items-start gap-2 rounded-lg border border-slate-800 bg-navy-950/60 px-3 py-2 text-xs text-slate-200"
                    >
                      <AlertTriangle className="h-3.5 w-3.5 text-amber-400 shrink-0 mt-0.5" />
                      <span>{ind}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-xs text-slate-400">
                  No overt heuristic anomalies flagged in this submission.
                </p>
              )}
            </div>

            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Recommended Safety Actions
              </p>
              <ul className="space-y-1.5">
                {report.recommended_safety_actions.map((action, i) => (
                  <li
                    key={i}
                    className="flex items-start gap-2 text-xs text-emerald-200 bg-emerald-500/5 border border-emerald-500/20 rounded-lg px-3 py-2"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                    <span>{action}</span>
                  </li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Globe2 className="h-4 w-4 text-blue-400" />
            External Threat Intelligence Findings
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2.5 pr-4">Provider</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Verdict</th>
                  <th className="py-2.5 pr-4">Details</th>
                  <th className="py-2.5">Checked At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {report.external_intelligence_findings.map((finding, idx) => {
                  const statusTone =
                    finding.status === 'DETECTED'
                      ? 'bg-rose-500/15 text-rose-300 border-rose-500/40'
                      : finding.status === 'SUSPICIOUS'
                        ? 'bg-amber-500/15 text-amber-300 border-amber-500/40'
                        : finding.status === 'CLEAN'
                          ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                          : 'bg-slate-700/40 text-slate-300 border-slate-600/50';
                  return (
                    <tr key={idx}>
                      <td className="py-2.5 pr-4 font-medium text-white">{finding.provider}</td>
                      <td className="py-2.5 pr-4">
                        <Badge className={statusTone}>{finding.status}</Badge>
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-slate-300">{finding.verdict || '—'}</td>
                      <td className="py-2.5 pr-4 text-slate-400">{finding.details}</td>
                      <td className="py-2.5 font-mono text-slate-500">{formatDateTime(finding.checked_at)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
};
