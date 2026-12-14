import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Briefcase,
  Globe,
  Mail,
  MessageSquareWarning,
  Phone,
  QrCode,
  ShoppingBag,
  TrendingUp,
} from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import { Card, CardContent } from '@/components/ui/primitives';

const scanners = [
  {
    to: '/scan/url',
    title: 'URL & Phishing Website Analysis',
    desc: 'Inspect suspicious links using ML lexical + TF-IDF models and live threat intel.',
    icon: <Globe className="h-6 w-6 text-cyan-400" />,
  },
  {
    to: '/scan/sms',
    title: 'SMS Scam Detection',
    desc: 'Analyze smishing text messages, OTP traps, courier lures, and bank impersonation.',
    icon: <MessageSquareWarning className="h-6 w-6 text-blue-400" />,
  },
  {
    to: '/scan/email',
    title: 'Email Phishing Detection',
    desc: 'Evaluate sender domains, pretext urgency, and credential-harvesting email bodies.',
    icon: <Mail className="h-6 w-6 text-cyan-400" />,
  },
  {
    to: '/scan/job',
    title: 'Fake Job Offer Detection',
    desc: 'Detect upfront fee scams, suspicious recruiter emails, and inflated compensation traps.',
    icon: <Briefcase className="h-6 w-6 text-emerald-400" />,
  },
  {
    to: '/scan/investment',
    title: 'Investment Scam Analysis',
    desc: 'Identify guaranteed crypto/forex return pitches and unlicensed investment fraud.',
    icon: <TrendingUp className="h-6 w-6 text-amber-400" />,
  },
  {
    to: '/scan/qr',
    title: 'QR Code Destination Scanner',
    desc: 'Upload a QR code image or payload to decode and inspect hidden destinations.',
    icon: <QrCode className="h-6 w-6 text-cyan-400" />,
  },
  {
    to: '/scan/phone',
    title: 'Suspicious Phone Number Analysis',
    desc: 'Check international/VoIP prefixes, telecom risk heuristics, and community reports.',
    icon: <Phone className="h-6 w-6 text-blue-400" />,
  },
  {
    to: '/scan/shopping',
    title: 'Online Shopping Scam Detection',
    desc: 'Assess storefront URLs, unrealistic discounts, and high-risk payment demands.',
    icon: <ShoppingBag className="h-6 w-6 text-rose-400" />,
  },
];

export const AIScamScannerPage: React.FC = () => {
  return (
    <AppShell
      title="AI Scam Scanner Hub"
      subtitle="Select an analysis engine to evaluate links, messages, emails, offers, phone numbers, or QR codes"
    >
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {scanners.map((item) => (
          <Link key={item.to} to={item.to} className="group">
            <Card className="h-full transition-all group-hover:border-cyan-500/50 group-hover:shadow-cyber">
              <CardContent className="p-5 flex flex-col justify-between h-full space-y-4">
                <div className="space-y-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-navy-950 border border-slate-800">
                    {item.icon}
                  </div>
                  <h3 className="text-sm font-bold text-white group-hover:text-cyan-300 transition-colors">
                    {item.title}
                  </h3>
                  <p className="text-xs text-slate-400 leading-relaxed">{item.desc}</p>
                </div>
                <div className="flex items-center gap-1.5 text-xs font-medium text-cyan-400">
                  Launch Analyzer <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-1" />
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </AppShell>
  );
};
