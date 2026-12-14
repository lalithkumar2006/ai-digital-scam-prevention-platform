# System Design, Folder Structure & 12-Phase Implementation Roadmap

## 1. Repository Layout

```text
ai-digital-scam-prevention-platform/
├── frontend/                  # React + TypeScript + Vite + Tailwind + Shadcn UI + Recharts + Framer Motion
├── backend/                   # Python 3.11 + FastAPI + SQLAlchemy + Alembic + Pydantic
├── ml_models/                 # Training scripts, evaluation suites, SHAP/LIME explainers, saved .joblib artifacts
├── datasets/                  # Public dataset acquisition scripts, licenses, normalized training corpora
├── database/                  # PostgreSQL DDL reference, backup/recovery scripts, seed utilities
├── excel_integration/         # Separate Excel DB Management Module (OpenPyXL + Graph API + Bidirectional Sync)
├── docs/                      # Complete 17-part technical & project documentation
├── tests/                     # Comprehensive automated test suite (Backend, DB, ML, Threat Intel, Excel Sync)
├── docker/                    # Production Dockerfiles for backend & frontend
├── scripts/                   # Environment bootstrap, DB backup/restore, end-to-end verification
├── .github/workflows/         # CI/CD pipelines (tests + Cloudflare Pages & container deploy)
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## 2. Bidirectional Excel Sync Design

### Authoritative Hierarchy
- **PostgreSQL** is always the authoritative system of record.
- **Microsoft Excel** (`Digital_Scam_Prevention_Database.xlsx`) hosted in OneDrive / SharePoint via Microsoft Graph API is an authorized secondary management interface.
- Locally downloaded workbooks are read-only point-in-time exports and are clearly marked as disconnected from automatic cloud sync.

### 11 Worksheets & Column Access Policy
| # | Worksheet | Editable Columns (Authorized Admin Only) | Read-Only / Protected Columns |
|---|---|---|---|
| 1 | `Users` | `Account Status` (`active`, `suspended`, `pending`, `locked`) | `User ID`, `Full Name`, `Email`, `Role`, `Created Date`, `Last Updated` |
| 2 | `Scan History` | *(None — Read-Only)* | All columns (`Scan ID`, `User ID`, `Scan Type`, `Submitted Input`, `Scan Date`, `Status`, `Risk Score`, `Classification`) |
| 3 | `Scan Results` | *(None — Read-Only)* | All columns |
| 4 | `Threat Intelligence` | `Threat Category`, `Reputation`, `Verification Status` | `Threat ID`, `Indicator Type`, `Indicator Value`, `Threat Source`, `First Seen`, `Last Updated` |
| 5 | `Threat Reports` | `Report Status` (`pending`, `investigating`, `verified`, `rejected`) | `Report ID`, `Submitted By`, `Threat Type`, `Description`, `Evidence Reference`, `Reviewed By`, `Submission Date` |
| 6 | `Notifications` | `Read Status` (`Read`, `Unread`) | `Notification ID`, `User ID`, `Notification Type`, `Message`, `Created Date` |
| 7 | `Model Evaluations` | *(None — Read-Only)* | All columns |
| 8 | `API Integration Logs` | *(None — Read-Only)* | All columns |
| 9 | `Audit Logs` | *(None — Read-Only)* | All columns |
| 10 | `Excel Sync Logs` | *(None — Read-Only)* | All columns |
| 11 | `System Summary` | *(None — Formula / Query Driven)* | All summary KPIs |

### Sync Flows
1. **PG -> Excel (Outbox Pattern)**: Mutations on tracked tables enqueue an idempotent `excel_sync_outbox` item within the same DB transaction. A background worker batches and upserts rows to the connected cloud workbook via Microsoft Graph API (or local staging workbook when cloud OAuth isn't yet connected) with exponential-backoff retry.
2. **Excel -> PG (Webhook + Delta + Fallback Reconciliation)**: Microsoft Graph change notifications trigger `/api/v1/excel/webhook`, which runs a Graph `/delta` query, compares changed editable cells against baseline snapshots & `row_version`, validates enums/permissions, rejects edits to primary keys/read-only columns, flags concurrent version mismatches into `excel_sync_conflicts`, applies valid updates transactionally in PostgreSQL, and logs both `audit_logs` and `excel_sync_logs`.

## 3. Unified Risk & Explainability Pipeline

1. **Domain Preprocessing & Feature Extraction**:
   - **URL**: Lexical features (length, entropy, digit/symbol ratios, IP host, punycode, subdomain depth, TLD risk, suspicious tokens) + character n-gram TF-IDF.
   - **SMS / Email / Job / Investment / Shopping**: Cleaned NLP text + TF-IDF bigrams + domain-specific heuristic signals (urgency, credential harvesting, advance-fee, guaranteed returns, brand impersonation, unverified recruiter domains).
   - **Phone Number**: Country code, numbering plan validation, toll-free/VoIP patterns, known scam prefix & report correlation.
   - **QR Code**: Image decode (`OpenCV QRCodeDetector`) -> extracted payload -> URL/UPI/text classification -> routed through URL + Threat Intel pipeline.
2. **Model Ensemble & Benchmark**: Trains Logistic Regression, Random Forest, and XGBoost per domain, persists real confusion matrices, Accuracy, Precision, Recall, F1, ROC-AUC, and PR-AUC, and activates the top-performing pipeline.
3. **Explainability (SHAP + LIME)**: Generates top positive/negative risk contributors per prediction plus plain-English rationale and tailored recommended safety actions.
4. **External Intelligence Fusion**: Combines ML probability (`0–100`) with weighted findings from Google Safe Browsing, URLhaus, PhishTank, AbuseIPDB, VirusTotal, OpenPhish, and CERT-In. Unavailable providers are explicitly flagged as `UNAVAILABLE` and never treated as safe.

## 4. 12-Phase Execution Roadmap

1. **Phase 1**: Architecture, ER Diagram, System Design, Repository Layout (Current)
2. **Phase 2**: Dark-Navy Cybersecurity React + TS Frontend (all 23 pages + API client + Zod forms)
3. **Phase 3**: FastAPI Backend, SQLAlchemy Models (17+1 tables), Alembic Migrations, JWT/RBAC
4. **Phase 4**: ML Datasets & Multi-Model Training Pipeline (URL, SMS, Email, Job, Investment)
5. **Phase 5**: External Threat Intelligence Integrations (7 providers + caching + rate limiting + logging)
6. **Phase 6**: SHAP/LIME Explainability & Unified Scam Risk Engine (+ QR, Phone, Shopping analyzers)
7. **Phase 7**: Excel Database Management Module (11-sheet OpenPyXL builder + Graph API bidirectional sync + conflict resolution)
8. **Phase 8**: Admin Portal, Audit Logs, Health Monitoring & Hardening
9. **Phase 9**: Comprehensive Automated Test Suite (Frontend, API, DB, ML, Threat Intel, Excel Sync)
10. **Phase 10**: GitHub Repository Creation & Verification (`lalithkumar2006/ai-digital-scam-prevention-platform`)
11. **Phase 11**: Cloudflare Pages Frontend + Containerized Backend + Managed PG/Redis Deployment
12. **Phase 12**: Production End-to-End Verification & Complete 17-Document Technical Documentation
