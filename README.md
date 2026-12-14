# AegisScam AI — AI-Powered Digital Scam Prevention & Intelligent Threat Analysis Platform

A production-oriented cybersecurity platform combining multi-domain Machine Learning (`Logistic Regression`, `Random Forest`, `XGBoost`), **SHAP & LIME Explainable AI**, external **Threat Intelligence integrations**, a **17-table PostgreSQL** authoritative database, **FastAPI** backend, **React + TypeScript + Tailwind** dark-navy UI, and **controlled bidirectional Microsoft Excel synchronization** (`Digital_Scam_Prevention_Database.xlsx`) via OpenPyXL and Microsoft Graph API.

## Key Capabilities

- **Multi-Category Threat Detection**:
  - Phishing Website & Malicious URL Analysis
  - SMS Scam & Smishing Detection
  - Email Phishing & Header Anomaly Detection
  - Fake Job Offer Screening
  - Investment & Crypto Scam Indicator Analysis
  - Online Shopping Storefront Fraud Detection
  - Suspicious Phone Number Analysis (`phonenumbers` E.164 + vishing heuristics)
  - QR Code Destination & UPI Payload Inspection (`OpenCV QRCodeDetector`)
- **Explainable AI (SHAP + LIME)**: Every assessment reports a `0–100` risk score, `Safe` / `Suspicious` / `Malicious` classification (never guaranteeing safety), confidence score, feature-level attribution charts, natural-language explanation, and actionable safety recommendations.
- **External Threat Intelligence**: Google Safe Browsing, URLhaus, PhishTank, AbuseIPDB, VirusTotal, OpenPhish, and CERT-In advisories with environment-based credentials, Redis TTL caching, rate limiting, timeouts, and `api_integration_logs`. Unavailable feeds are explicitly marked `UNAVAILABLE` and never treated as clean.
- **Bidirectional Excel Database Management**: Generates `Digital_Scam_Prevention_Database.xlsx` across 11 formatted worksheets with transactional outbox updates (`PG → Excel`) and validated webhook/delta/reconciliation ingestion (`Excel → PG`) with row-version conflict resolution.
- **Role-Based Admin Console**: User/role governance, threat report verification, ML benchmark comparison, API integration health, audit trail, and Excel sync conflict manager.

## Repository Structure

```text
ai-digital-scam-prevention-platform/
├── frontend/                  # React 18 + TypeScript + Vite + Tailwind + Shadcn UI + Recharts
├── backend/                   # Python 3.11 + FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic
├── ml_models/                 # Multi-domain ML trainers, evaluators, SHAP/LIME explainers, artifacts
├── datasets/                  # Public dataset fetchers & normalized training corpora
├── database/                  # PostgreSQL DDL notes and backup/restore scripts
├── excel_integration/         # Separate 11-sheet OpenPyXL + Microsoft Graph bidirectional sync engine
├── docs/                      # Architecture, ER diagram, UML/DFD, API, ML, Excel & Project documentation
├── tests/                     # Automated pytest suite (Auth/RBAC, Scans/ML/Intel, Bidirectional Excel Sync)
├── docker/                    # Production Dockerfiles and Nginx reverse proxy config
├── scripts/                   # Admin bootstrap script
├── .github/workflows/         # CI verification + Cloudflare Pages CD workflow
├── docker-compose.yml
└── .env.example
```

## Quick Start (Local Development)

### 1. Environment Configuration
```bash
cp .env.example .env
# Edit .env with PostgreSQL credentials, SECRET_KEY, and optional external threat intel / Microsoft Graph OAuth keys
```

### 2. PostgreSQL & Redis (or Docker Compose)
```bash
docker compose up -d postgres redis
```

### 3. Train ML Models & Run Backend
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt

# Build datasets & train Logistic Regression, Random Forest, and XGBoost across 5 domains
python ml_models/training/train_all.py

# Run Alembic database migrations & bootstrap admin account
cd backend
alembic upgrade head
python ../scripts/seed_admin.py
uvicorn app.main:app --reload --port 8000
```

### 4. Start Frontend
```bash
cd frontend
npm install
npm run dev
```
Visit `http://localhost:5173` (API Swagger docs at `http://localhost:8000/docs`).

## Testing
```bash
# Backend, ML, Threat Intel & Bidirectional Excel Sync tests
pytest -v tests/

# Frontend typecheck, build & Vitest unit tests
cd frontend && npm run build && npm test
```

## Documentation Index
- [System Architecture](docs/01_SYSTEM_ARCHITECTURE.md)
- [Database ER Diagram](docs/02_DATABASE_ER_DIAGRAM.md)
- [Implementation Roadmap](docs/03_IMPLEMENTATION_ROADMAP.md)
- [UML, Use Case, DFD & Activity Diagrams](docs/04_UML_AND_FLOW_DIAGRAMS.md)
- [REST API Reference](docs/05_API_DOCUMENTATION.md)
- [Installation & Deployment Guide](docs/06_INSTALLATION_AND_DEPLOYMENT_GUIDE.md)
- [Excel Bidirectional Synchronization Guide](docs/07_EXCEL_SYNCHRONIZATION_GUIDE.md)
- [ML & Explainability Methodology](docs/08_ML_AND_EXPLAINABILITY_METHODOLOGY.md)
- [Model Evaluation Report](docs/09_MODEL_EVALUATION_REPORT.md)
- [Security & Access Control](docs/10_SECURITY_AND_COMPLIANCE.md)
- [User & Administrator Manual](docs/11_USER_AND_ADMIN_MANUAL.md)
- [Final-Year Project Report](docs/12_FINAL_YEAR_PROJECT_REPORT.md)
- [Testing & Verification Report](docs/13_TESTING_REPORT.md)
