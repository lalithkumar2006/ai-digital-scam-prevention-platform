import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { LandingPage } from '@/pages/LandingPage';
import { ScanReportCard } from '@/components/scanners/ScanReportCard';
import type { ScanReport } from '@/types/api';

describe('AegisScam AI Frontend Components', () => {
  it('renders landing page security disclaimer and scanner capabilities', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getAllByText(/AEGISSCAM AI/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/never guarantees an item is completely risk-free/i)).toBeInTheDocument();
    expect(screen.getByText(/Phishing & Malicious URLs/i)).toBeInTheDocument();
  });

  it('renders structured scan report with all required cybersecurity fields', () => {
    const sampleReport: ScanReport = {
      scan_id: 'scan-1234',
      input_category: 'url',
      submitted_content: 'https://login-verify.example.com',
      classification: 'Malicious',
      risk_score: 91,
      model_confidence: 0.94,
      threat_category: 'Credential Phishing',
      external_intelligence_findings: [
        {
          provider: 'URLhaus',
          status: 'DETECTED',
          verdict: 'malware_download',
          confidence: 0.95,
          details: 'Matched malicious payload URL',
          checked_at: '2026-12-14T12:00:00Z',
        },
      ],
      suspicious_indicators: ['High lexical entropy', 'Deceptive brand keyword'],
      explainability_factors: [
        {
          feature: 'brand_impersonation_token',
          impact: 0.42,
          direction: 'risk_increasing',
          method: 'SHAP',
          description: 'Contains login-verify keyword combination',
        },
      ],
      ai_explanation: 'Strong phishing indicators detected by XGBoost and URLhaus.',
      recommended_safety_actions: ['Do not enter credentials', 'Block domain'],
      safety_disclaimer: 'Always verify sender identity out-of-band.',
      model_version: 'url-xgboost-v1',
      scan_timestamp: '2026-12-14T12:00:00Z',
      status: 'completed',
    };

    render(<ScanReportCard report={sampleReport} />);
    expect(screen.getByText(/scan-1234/i)).toBeInTheDocument();
    expect(screen.getByText('91')).toBeInTheDocument();
    expect(screen.getByText('Malicious')).toBeInTheDocument();
    expect(screen.getByText('URLhaus')).toBeInTheDocument();
    expect(screen.getByText(/High lexical entropy/i)).toBeInTheDocument();
  });
});
