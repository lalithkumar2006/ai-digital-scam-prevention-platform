# Database Architecture & Entity-Relationship Diagram

**Target Database**: PostgreSQL (`digital_scam_prevention_db`)
**ORM / Migrations**: SQLAlchemy 2.0 + Alembic

## 1. Complete ER Diagram

```mermaid
erDiagram
    users ||--o{ user_roles : has
    roles ||--o{ user_roles : assigned_to
    users ||--o{ scans : submits
    scans ||--o| scan_results : produces
    users ||--o{ threat_reports : reports
    users ||--o{ threat_reports : reviews
    users ||--o{ notifications : receives
    users ||--o{ audit_logs : performs
    threat_sources ||--o{ threats : supplies
    threats ||--o{ threat_indicators : contains
    model_versions ||--o{ model_evaluations : evaluated_by
    model_versions ||--o{ scan_results : used_in
    excel_sync_logs ||--o{ excel_sync_conflicts : may_raise
    users ||--o{ excel_sync_conflicts : resolves
    users ||--o{ system_settings : updates

    users {
        uuid id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        varchar account_status
        boolean is_verified
        int row_version
        timestamptz last_login_at
        timestamptz created_at
        timestamptz updated_at
    }

    roles {
        uuid id PK
        varchar name UK
        text description
        timestamptz created_at
    }

    user_roles {
        uuid id PK
        uuid user_id FK
        uuid role_id FK
        timestamptz assigned_at
    }

    scans {
        uuid id PK
        uuid user_id FK
        varchar scan_type
        text raw_content_hash
        text masked_input
        text raw_input_preview
        varchar status
        numeric risk_score
        varchar classification
        int row_version
        timestamptz created_at
        timestamptz updated_at
    }

    scan_results {
        uuid id PK
        uuid scan_id FK
        uuid model_version_id FK
        varchar prediction
        numeric confidence_score
        varchar threat_category
        jsonb suspicious_indicators
        jsonb external_intel_findings
        jsonb explainability_data
        text ai_explanation
        jsonb recommended_actions
        varchar model_version_tag
        timestamptz analyzed_at
    }

    threat_sources {
        uuid id PK
        varchar name UK
        varchar provider_type
        varchar base_url
        varchar availability_status
        int rate_limit_per_min
        timestamptz last_checked_at
        timestamptz created_at
    }

    threats {
        uuid id PK
        uuid source_id FK
        varchar indicator_type
        varchar indicator_value
        varchar threat_category
        varchar reputation
        numeric severity_score
        varchar verification_status
        int row_version
        timestamptz first_seen
        timestamptz last_updated
    }

    threat_indicators {
        uuid id PK
        uuid threat_id FK
        varchar key
        text value
        numeric confidence
        timestamptz created_at
    }

    threat_reports {
        uuid id PK
        uuid submitted_by FK
        uuid reviewed_by FK
        varchar threat_type
        text target_indicator
        text description
        text evidence_reference
        varchar report_status
        text reviewer_notes
        int row_version
        timestamptz created_at
        timestamptz updated_at
    }

    notifications {
        uuid id PK
        uuid user_id FK
        varchar notification_type
        varchar title
        text message
        boolean is_read
        jsonb metadata_json
        timestamptz created_at
    }

    model_versions {
        uuid id PK
        varchar domain
        varchar model_name
        varchar version_tag
        varchar artifact_path
        boolean is_active
        jsonb feature_schema
        timestamptz trained_at
    }

    model_evaluations {
        uuid id PK
        uuid model_version_id FK
        varchar dataset_name
        int sample_count
        numeric accuracy
        numeric precision_score
        numeric recall_score
        numeric f1_score
        numeric roc_auc
        numeric pr_auc
        jsonb confusion_matrix
        timestamptz evaluated_at
    }

    audit_logs {
        uuid id PK
        uuid user_id FK
        varchar action
        varchar resource
        varchar resource_id
        varchar action_status
        varchar ip_address
        jsonb details
        timestamptz created_at
    }

    api_integration_logs {
        uuid id PK
        varchar provider
        varchar request_type
        int http_status
        varchar response_status
        int latency_ms
        text error_details
        timestamptz created_at
    }

    excel_sync_logs {
        uuid id PK
        varchar direction
        varchar worksheet
        varchar record_id
        varchar sync_status
        int attempt_count
        text error_details
        jsonb payload_snapshot
        timestamptz synced_at
    }

    excel_sync_conflicts {
        uuid id PK
        uuid sync_log_id FK
        varchar worksheet
        varchar record_id
        varchar field_name
        jsonb pg_snapshot
        jsonb excel_snapshot
        int pg_version
        int excel_version
        varchar resolution_status
        uuid resolved_by FK
        text resolution_note
        timestamptz created_at
        timestamptz resolved_at
    }

    system_settings {
        uuid id PK
        varchar setting_key UK
        text setting_value
        boolean is_secret
        text description
        uuid updated_by FK
        int row_version
        timestamptz updated_at
    }

    excel_sync_outbox {
        uuid id PK
        varchar worksheet
        varchar record_id
        varchar operation
        jsonb row_payload
        int source_version
        varchar status
        int retry_count
        text last_error
        timestamptz next_retry_at
        timestamptz created_at
        timestamptz processed_at
    }
```

## 2. Table Inventory (17 Core Required Tables + Transactional Outbox)

1. `users` — Registered platform accounts (`active`, `suspended`, `pending`, `locked`), optimistic `row_version`.
2. `roles` — Canonical roles (`user`, `analyst`, `admin`).
3. `user_roles` — Many-to-many user-role assignment with unique `(user_id, role_id)` constraint.
4. `scans` — Every user scan request (`url`, `sms`, `email`, `job`, `investment`, `qr`, `phone`, `shopping`), masked input, risk score (`0..100`), classification (`Safe`, `Suspicious`, `Malicious`).
5. `scan_results` — Detailed AI prediction, model confidence, suspicious indicators, external intelligence findings, SHAP/LIME explainability JSON, human-readable AI explanation, recommended actions.
6. `threats` — Known/verified threat indicators (`url`, `domain`, `ip`, `phone`, `email`, `upi`, `hash`), reputation, severity, verification status (`unverified`, `verified`, `false_positive`, `archived`), optimistic `row_version`.
7. `threat_indicators` — Granular IOC attributes linked to `threats`.
8. `threat_sources` — Registry of integrated intelligence feeds (Google Safe Browsing, URLhaus, PhishTank, AbuseIPDB, VirusTotal, OpenPhish, CERT-In, Community Report).
9. `threat_reports` — User-submitted scam reports with evidence reference, review workflow (`pending`, `investigating`, `verified`, `rejected`), optimistic `row_version`.
10. `notifications` — Security alerts, scan alerts, sync alerts, report status alerts with `is_read` status.
11. `model_versions` — Versioned ML model registry per scam domain with active model flag and artifact URI.
12. `model_evaluations` — Real computed metrics (`accuracy`, `precision_score`, `recall_score`, `f1_score`, `roc_auc`, `pr_auc`, `confusion_matrix`) generated during training/evaluation.
13. `audit_logs` — Immutable security/admin/sync audit trail (`user_id`, `action`, `resource`, `action_status`, IP, structured diff details).
14. `api_integration_logs` — Every outbound call to external threat intel & Microsoft Graph API with HTTP status, latency, and error details.
15. `excel_sync_logs` — Every synchronization event (`PG_TO_EXCEL`, `EXCEL_TO_PG`, `RECONCILE`, `REBUILD`), worksheet, record ID, status, and error details.
16. `excel_sync_conflicts` — Version/value conflicts detected during bidirectional Excel sync, storing both PostgreSQL and Excel snapshots for admin resolution.
17. `system_settings` — Runtime configuration (non-secret operational settings, Excel OneDrive/SharePoint workbook path, delta token, sync interval, risk thresholds).
18. `excel_sync_outbox` — Supporting transactional outbox table written inside the same database transaction as application writes so PostgreSQL-to-Excel sync is guaranteed reliable, idempotent, and non-blocking.
