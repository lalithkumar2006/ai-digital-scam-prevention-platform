# User & Administrator Manual

## Part A: End-User Guide

1. **Register & Sign In**:
   - Open `/` (Landing Page), click **Create Account**, provide full name, email, and a strong password (min 8 chars, uppercase + digit).
2. **Analyze Potential Scams (`/scanner`)**:
   - Choose one of 8 analyzers: **URL Analysis**, **SMS Analysis**, **Email Analysis**, **Job Scam Detection**, **Investment Scam Analysis**, **QR Code Scanner**, **Phone Number**, or **Online Shopping**.
   - Review the structured **Threat Assessment Report**: Risk Score (`0–100`), Classification (`Safe`, `Suspicious`, `Malicious`), SHAP/LIME feature drivers, External Threat Intel statuses, and Recommended Safety Actions.
3. **Report New Scams (`/reports`)**:
   - Submit suspicious URLs, phone numbers, or messages with evidence notes; track review status (`pending` → `investigating` → `verified` / `rejected`) and receive notifications when verified.
4. **Inspect History & Alerts (`/history`, `/notifications`)**:
   - Filter past scans by category or classification and inspect full archived reports.

## Part B: Administrator Guide

1. **Admin Dashboard (`/admin`)**:
   - Verify live PostgreSQL, Redis, ML Engine, Excel Worker, and External Threat Intel provider health.
2. **User & Role Governance (`/admin/users`)**:
   - Update user account statuses (`active`, `suspended`, `pending`, `locked`) and assign roles (`user`, `analyst`, `admin`). Changes propagate automatically to Sheet 1 (`Users`) via the outbox worker.
3. **Threat Verification (`/admin/threats`)**:
   - Review submitted Threat Reports; clicking **Verify & Promote** automatically inserts the indicator into PostgreSQL `threats` and queues Sheet 4 (`Threat Intelligence`) & Sheet 5 (`Threat Reports`) updates.
4. **ML Model Benchmarks (`/admin/models`)**:
   - Compare Accuracy, Precision, Recall, F1, ROC-AUC, and PR-AUC across Logistic Regression, Random Forest, and XGBoost, and switch the active inference model per domain.
5. **Excel Database Management (`/admin/excel`, `/admin/excel/logs`)**:
   - Click **Connect Excel Account (OAuth)** to link OneDrive/SharePoint once `MICROSOFT_CLIENT_ID` & `MICROSOFT_CLIENT_SECRET` are configured.
   - Use **Generate Excel Workbook**, **Download Excel Workbook**, **Sync Now**, **View Synchronization Logs**, **Resolve Conflicts**, and **Rebuild Workbook**.
   - Note: Locally downloaded `.xlsx` files are static snapshots; bidirectional live sync runs only against the connected OneDrive/SharePoint workbook.
