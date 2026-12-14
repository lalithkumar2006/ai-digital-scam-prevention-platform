# System Architecture — AI-Powered Digital Scam Prevention Platform

## 1. High-Level Overview

The **AI-Powered Digital Scam Prevention and Intelligent Threat Analysis Platform** (codenamed **AegisScam AI**) is a production-oriented, multi-tier cybersecurity platform combining:

1. **Modern Cybersecurity Frontend** (React 18 + TypeScript + Vite + Tailwind CSS + Shadcn-style UI + Recharts + Framer Motion) deployed on **Cloudflare Pages**.
2. **Modular FastAPI Backend** (Python 3.11 + FastAPI + SQLAlchemy 2.0 + Pydantic v2 + Alembic) exposing versioned REST APIs (`/api/v1/*`) with JWT authentication, refresh-token rotation, RBAC (`user`, `analyst`, `admin`), and Redis-backed rate limiting & caching.
3. **PostgreSQL Authoritative Database** (`digital_scam_prevention_db`) with 17 domain/audit/ML/sync tables plus a transactional outbox table (`excel_sync_outbox`) guaranteeing ACID persistence and crash-safe synchronization.
4. **Multi-Domain AI/ML & Explainability Engine** comparing Logistic Regression, Random Forest, and XGBoost across 5 specialized scam domains (Malicious URL, SMS Scam, Email Phishing, Fake Job Offer, Investment Scam), supplemented by dedicated analyzers for Online Shopping Scams, Suspicious Phone Numbers, and QR Code Destinations, with **SHAP** and **LIME** local/global explanations.
5. **External Threat Intelligence Aggregator** querying Google Safe Browsing, URLhaus, PhishTank, AbuseIPDB, VirusTotal, OpenPhish, and CERT-In advisories with strict timeouts, Redis TTL caching, token-bucket rate limiting, circuit-breaker degradation, and full `api_integration_logs` telemetry.
6. **Bidirectional Excel Database Management System** generating a professionally formatted 11-sheet `Digital_Scam_Prevention_Database.xlsx` workbook via OpenPyXL and synchronizing changes bidirectionally with Microsoft OneDrive / SharePoint via Microsoft Graph API (webhooks, delta queries, scheduled reconciliation fallback, and optimistic version-based conflict resolution).

## 2. Logical Architecture Diagram

```mermaid
flowchart TB
    subgraph ClientTier["Client & Edge Tier (Cloudflare)"]
        Browser["Web Browser (23 Cybersecurity Views)"]
        CFPages["Cloudflare Pages (React + Vite + TS)"]
        CFDNS["Cloudflare DNS / WAF / TLS"]
    end

    subgraph APITier["Backend Application Tier (FastAPI / Python 3.11)"]
        FastAPI["FastAPI REST Gateway (/api/v1)"]
        AuthRBAC["JWT + Refresh + RBAC Guard"]
        ScanOrch["Unified Scan & Risk Engine"]
        MLEngine["ML Inference Engine (LR / RF / XGBoost + TF-IDF)"]
        XAIEngine["Explainable AI (SHAP + LIME)"]
        ThreatAgg["Threat Intel Aggregator (7 Providers)"]
        ExcelMod["Excel Management & Sync Worker"]
    end

    subgraph DataTier["Persistence & Cache Tier"]
        PG[("PostgreSQL 17\ndigital_scam_prevention_db\n(17 Tables + Outbox)")]
        Redis[("Redis\n(Cache, Rate Limits, Sessions)")]
        Artifacts["ML Artifacts & Local Exports\n(or Cloudflare R2)"]
    end

    subgraph ExternalTier["External Integrations"]
        TI["Google Safe Browsing, URLhaus,\nPhishTank, AbuseIPDB, VirusTotal,\nOpenPhish, CERT-In"]
        MSGraph["Microsoft Graph API\n(OneDrive / SharePoint .xlsx\nWebhooks + Delta Queries)"]
    end

    Browser --> CFDNS --> CFPages
    Browser -->|HTTPS + JWT| FastAPI
    FastAPI --> AuthRBAC
    FastAPI --> ScanOrch
    ScanOrch --> MLEngine
    ScanOrch --> XAIEngine
    ScanOrch --> ThreatAgg
    ThreatAgg -->|Timeouts + Caching| TI
    ScanOrch --> PG
    AuthRBAC --> Redis
    ThreatAgg --> Redis
    MLEngine --> Artifacts
    PG -->|Transactional Outbox| ExcelMod
    ExcelMod <-->|OAuth 2.0 + Graph API| MSGraph
```

## 3. Core Architectural Principles

1. **PostgreSQL as Single Source of Truth**: Every user, scan, ML evaluation, threat indicator, notification, audit entry, and Excel sync record persists in PostgreSQL. No mock arrays or `localStorage` databases are ever used as data stores.
2. **Never Guarantee "Safe"**: The unified risk engine outputs `Safe`, `Suspicious`, or `Malicious` with a `0–100` risk score and explicitly appends a safety disclaimer when classified as `Safe` ("No confirmed threat indicators detected at scan time; absence of detection does not guarantee safety.").
3. **Fail-Closed External Intelligence**: If any external threat intelligence provider is unconfigured, timed out, rate-limited, or returns HTTP 5xx, it is marked `UNAVAILABLE` / `DEGRADED` in `api_integration_logs` and the scan report—never interpreted as "Clean".
4. **Non-Blocking Asynchronous Excel Sync**: Application writes commit atomically to PostgreSQL along with an `excel_sync_outbox` record; background workers push idempotent updates to OneDrive/SharePoint asynchronously without stalling user HTTP requests.
5. **Zero-Trust Excel Inbound Validation**: Incoming Excel edits via Graph webhooks, delta polling, or manual sync trigger strict schema checks, immutable PK enforcement, read-only column protection, user authorization verification, and version-based conflict detection before writing to PostgreSQL.

## 4. Security & Access Control Boundaries

- **Authentication**: Argon2/bcrypt password hashing (`passlib[bcrypt]`), short-lived HS256/RS256 JWT access tokens (`15–30 min`), revocable refresh tokens stored with hashes/Redis JTI tracking.
- **Authorization (RBAC)**:
  - `user`: Run all scam scanners, view own scan history, submit threat reports, manage own notifications/profile.
  - `analyst`: All `user` permissions + verify threat indicators, review threat reports, inspect threat intelligence feeds.
  - `admin`: Full access to Admin Dashboard, User/Role management, System Settings, Audit Logs, Model Performance, API Integration status, and Bidirectional Excel Sync & Conflict Resolution.
- **Input Masking & Privacy**: Sensitive submissions (API tokens, OTPs, PII in SMS/emails/URLs) are masked in stored/displayed previews and Excel exports while preserving secure analytical hashes for deduplication.
- **Credential Hygiene**: All API keys, database URLs, JWT secrets, and Microsoft OAuth credentials live strictly in environment variables (`.env` locally, secret stores in production) and are never committed or returned in API responses.
