import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  BrainCircuit,
  Briefcase,
  Database,
  FileSpreadsheet,
  Globe,
  Mail,
  MessageSquareWarning,
  Phone,
  QrCode,
  ShieldCheck,
  ShoppingBag,
  TrendingUp,
} from 'lucide-react';
import { Button, Card, CardContent } from '@/components/ui/primitives';

const capabilities = [
  {
    icon: <Globe className="h-5 w-5 text-cyan-400" />,
    title: 'Phishing & Malicious URLs',
    desc: 'Lexical entropy analysis + ML ensemble + Google Safe Browsing, URLhaus, PhishTank, OpenPhish, VirusTotal.',
  },
  {
    icon: <MessageSquareWarning className="h-5 w-5 text-blue-400" />,
    title: 'SMS & Smishing Detection',
    desc: 'TF-IDF NLP models trained to catch fake KYC alerts, urgent banking links, and delivery traps.',
  },
  {
    icon: <Mail className="h-5 w-5 text-cyan-400" />,
    title: 'Email Phishing Analysis',
    desc: 'Header/sender mismatch verification combined with semantic pretext and credential-harvesting detection.',
  },
  {
    icon: <Briefcase className="h-5 w-5 text-emerald-400" />,
    title: 'Fake Job Offer Detection',
    desc: 'Detects advance-fee recruitment scams, unverified recruiter domains, and unrealistic salary claims.',
  },
  {
    icon: <TrendingUp className="h-5 w-5 text-amber-400" />,
    title: 'Investment & Crypto Scams',
    desc: 'Flags guaranteed-return Ponzi language, impersonated trading platforms, and high-pressure Telegram lures.',
  },
  {
    icon: <QrCode className="h-5 w-5 text-cyan-400" />,
    title: 'QR Code & UPI Inspection',
    desc: 'Decodes QR images server-side with OpenCV and inspects destination URLs or payment payloads safely.',
  },
  {
    icon: <Phone className="h-5 w-5 text-blue-400" />,
    title: 'Suspicious Phone Analysis',
    desc: 'Evaluates numbering plan, high-risk VoIP/international prefixes, and correlated scam reports.',
  },
  {
    icon: <ShoppingBag className="h-5 w-5 text-rose-400" />,
    title: 'Online Shopping Fraud',
    desc: 'Detects counterfeit storefronts, suspiciously deep discounts, and unsafe payment demands.',
  },
];

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-[#050B18] text-slate-100 cyber-grid">
      <nav className="border-b border-slate-800/80 bg-navy-950/80 backdrop-blur-md sticky top-0 z-30">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-cyan-500 shadow-cyber">
              <ShieldCheck className="h-5 w-5 text-white" />
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-white">AEGISSCAM AI</span>
              <p className="text-[10px] font-mono uppercase tracking-widest text-cyan-400">
                Intelligent Threat Defense
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/login">
              <Button variant="ghost" size="sm">
                Sign In
              </Button>
            </Link>
            <Link to="/register">
              <Button variant="primary" size="sm">
                Create Account
              </Button>
            </Link>
          </div>
        </div>
      </nav>

      <header className="mx-auto max-w-7xl px-6 pt-16 pb-14">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="max-w-3xl space-y-6"
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-xs font-medium text-cyan-300">
            <BrainCircuit className="h-3.5 w-3.5" />
            Explainable ML (SHAP + LIME) • Live Threat Intel • PostgreSQL + Bidirectional Excel Sync
          </div>
          <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-white leading-tight">
            AI-Powered Digital Scam Prevention &{' '}
            <span className="bg-gradient-to-r from-blue-400 to-cyan-300 bg-clip-text text-transparent">
              Intelligent Threat Analysis
            </span>
          </h1>
          <p className="text-base sm:text-lg text-slate-300 leading-relaxed">
            Analyze suspicious URLs, SMS messages, phishing emails, fake job postings, investment
            pitches, online storefronts, phone numbers, and QR codes with transparent AI explanations
            and multi-source cybersecurity intelligence.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link to="/register">
              <Button size="lg">
                Launch Threat Scanner <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/login">
              <Button variant="outline" size="lg">
                Sign In to Console
              </Button>
            </Link>
          </div>
          <p className="text-xs text-slate-400 border-l-2 border-cyan-500/50 pl-3">
            Zero false certainty: AegisScam AI classifies artifacts as Safe, Suspicious, or
            Malicious and never guarantees an item is completely risk-free solely from the absence of
            known indicators.
          </p>
        </motion.div>
      </header>

      <section className="mx-auto max-w-7xl px-6 pb-14">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {capabilities.map((cap, idx) => (
            <Card key={idx} className="hover:border-cyan-500/40 transition-colors">
              <CardContent className="p-5 space-y-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-navy-950 border border-slate-800">
                  {cap.icon}
                </div>
                <h3 className="text-sm font-semibold text-white">{cap.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{cap.desc}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-6 pb-20">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <Card>
            <CardContent className="p-6 space-y-2">
              <Database className="h-6 w-6 text-blue-400" />
              <h3 className="text-base font-bold text-white">PostgreSQL Authoritative Core</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                17 normalized tables tracking scans, explainability reports, verified threats,
                evaluations, notifications, and audit logs inside ACID transactions.
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6 space-y-2">
              <BrainCircuit className="h-6 w-6 text-cyan-400" />
              <h3 className="text-base font-bold text-white">SHAP & LIME Explainability</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Every classification surfaces feature-level SHAP/LIME risk contributions, risk score
                (0–100), confidence, and actionable mitigation guidance.
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6 space-y-2">
              <FileSpreadsheet className="h-6 w-6 text-emerald-400" />
              <h3 className="text-base font-bold text-white">Bidirectional Cloud Excel Sync</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Generates a formatted 11-sheet Excel workbook synchronized automatically with
                OneDrive/SharePoint via Microsoft Graph outbox workers, webhooks, and delta queries.
              </p>
            </CardContent>
          </Card>
        </div>
      </section>
    </div>
  );
};
