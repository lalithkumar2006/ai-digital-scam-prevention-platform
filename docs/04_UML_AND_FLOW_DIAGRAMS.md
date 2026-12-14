# UML Use Case, Data Flow (DFD) & Activity Diagrams

> Note: Represented using GitHub-compatible Mermaid `flowchart` and `sequenceDiagram` blocks.

## 1. Use Case Overview

```mermaid
flowchart LR
    User(("Standard User"))
    Analyst(("Cyber Analyst"))
    Admin(("Administrator"))
    MSGraph(("Microsoft OneDrive /\nSharePoint Excel"))
    ThreatFeeds(("External Threat\nIntel Feeds"))

    User --> UC1["Run Multi-Domain Scam Scans\n(URL/SMS/Email/Job/Invest/QR/Phone/Shop)"]
    User --> UC2["View Structured XAI Reports & History"]
    User --> UC3["Submit Community Threat Reports"]
    User --> UC4["Read Security Notifications"]

    Analyst --> UC5["Verify Threats & Review Reports"]
    Analyst --> UC6["Inspect Threat Intelligence IOCs"]

    Admin --> UC7["Manage Users & RBAC Roles"]
    Admin --> UC8["Compare & Activate ML Models"]
    Admin --> UC9["Manage Cloud Excel Sync & Conflicts"]
    Admin --> UC10["Inspect Audit & API Integration Logs"]

    UC1 --> ThreatFeeds
    UC9 <--> MSGraph
```

## 2. Data Flow Diagram (Level 1)

```mermaid
flowchart TD
    Client["React Web UI"] -->|1. Scan Payload + JWT| API["FastAPI Gateway"]
    API -->|2. Mask Sensitive Data| Preproc["Feature & NLP Extractor"]
    Preproc -->|3. Vectorized Input| ML["ML Classifier + SHAP/LIME"]
    API -->|4. URL/Host/Domain| TI["Threat Intel Aggregator\n(Cached in Redis)"]
    ML -->|5. ML Prob + XAI| Risk["Unified Risk Assessment Engine"]
    TI -->|6. Feed Verdicts| Risk
    Risk -->|7. Save Scan, Result, Audit, Notif, Outbox| PG[("PostgreSQL\ndigital_scam_prevention_db")]
    PG -->|8. Transactional Outbox| Worker["Excel Sync Worker"]
    Worker -->|9. OAuth + Graph API Upsert| CloudExcel["OneDrive / SharePoint\nDigital_Scam_Prevention_Database.xlsx"]
    CloudExcel -->|10. Webhook / Delta Query| Worker
    Worker -->|11. Validate + Version Check| PG
```

## 3. Scan & Bidirectional Sync Activity Flow

```mermaid
sequenceDiagram
    actor U as User
    participant FE as React Frontend
    participant API as FastAPI Backend
    participant ML as ML + SHAP/LIME
    participant TI as Threat Feeds
    participant DB as PostgreSQL
    participant EX as Excel Sync Worker

    U->>FE: Submit suspicious URL or message
    FE->>API: POST /api/v1/scans/url (JWT)
    API->>ML: Predict scam probability + SHAP/LIME
    API->>TI: Query 7 external feeds (with timeouts & cache)
    ML-->>API: Score + feature attributions
    TI-->>API: Findings (DETECTED / CLEAN / UNAVAILABLE)
    API->>DB: ACID commit (scans, scan_results, notifications, audit_logs, outbox)
    DB-->>API: Committed
    API-->>FE: Structured ScanReport (Safe/Suspicious/Malicious)
    EX->>DB: Poll pending excel_sync_outbox
    EX->>EX: Update Digital_Scam_Prevention_Database.xlsx & upload via Graph API
    EX->>DB: Record SUCCESS in excel_sync_logs
```
