# Excel Database Management & Bidirectional Synchronization Guide

## 1. Architecture Overview
- **Authoritative Source**: PostgreSQL (`digital_scam_prevention_db`)
- **Cloud Workbook**: `Digital_Scam_Prevention_Database.xlsx` stored in Microsoft OneDrive or SharePoint (`MICROSOFT_ONEDRIVE_FOLDER_PATH`)
- **Static Exports**: Downloading the workbook via `/api/v1/excel/download` yields an immediate point-in-time OpenPyXL snapshot. Automatic bidirectional synchronization requires connecting Microsoft OneDrive/SharePoint via Microsoft OAuth 2.0 (`/api/v1/excel/connect`).

## 2. All 11 Worksheets

1. **Users** *(Editable by `admin`: `Account Status`)* — `User ID`, `Full Name`, `Email`, `Role`, `Account Status`, `Created Date`, `Last Updated`
2. **Scan History** *(Read-Only)* — `Scan ID`, `User ID`, `Scan Type`, `Submitted Input`, `Scan Date`, `Status`, `Risk Score`, `Classification`
3. **Scan Results** *(Read-Only)* — `Result ID`, `Scan ID`, `Prediction`, `Confidence Score`, `Threat Category`, `Suspicious Indicators`, `AI Explanation`, `Model Version`, `Analysis Date`
4. **Threat Intelligence** *(Editable by `admin`/`analyst`: `Threat Category`, `Reputation`, `Verification Status`)* — `Threat ID`, `Indicator Type`, `Indicator Value`, `Threat Category`, `Threat Source`, `Reputation`, `Verification Status`, `First Seen`, `Last Updated`
5. **Threat Reports** *(Editable by `admin`/`analyst`: `Report Status`)* — `Report ID`, `Submitted By`, `Threat Type`, `Description`, `Evidence Reference`, `Report Status`, `Reviewed By`, `Submission Date`
6. **Notifications** *(Editable: `Read Status`)* — `Notification ID`, `User ID`, `Notification Type`, `Message`, `Read Status`, `Created Date`
7. **Model Evaluations** *(Read-Only)* — `Evaluation ID`, `Model Name`, `Model Version`, `Accuracy`, `Precision`, `Recall`, `F1 Score`, `ROC-AUC`, `Evaluation Date`
8. **API Integration Logs** *(Read-Only)* — `Log ID`, `Provider`, `Request Type`, `Response Status`, `Error Details`, `Timestamp`
9. **Audit Logs** *(Read-Only)* — `Audit ID`, `User ID`, `Action`, `Resource`, `Action Status`, `Timestamp`
10. **Excel Sync Logs** *(Read-Only)* — `Sync ID`, `Direction`, `Worksheet`, `Record ID`, `Sync Status`, `Sync Timestamp`, `Error Details`
11. **System Summary** *(Formula / PostgreSQL Query Driven)* — Total Registered Users, Total Scans, Safe/Suspicious/Malicious counts, Threat Reports, Verified Threats, Last Sync Timestamp.

## 3. Synchronization Flows & Conflict Prevention
- **PostgreSQL → Excel**: Application mutations insert an idempotent `excel_sync_outbox` record within the same database transaction. FastAPI background tasks and the periodic reconciliation loop process pending outbox rows with exponential backoff without blocking HTTP requests.
- **Excel → PostgreSQL**: Incoming edits arrive via Microsoft Graph change notifications (`/api/v1/excel/webhook`), Graph `/delta` polling, or manual reconciliation (`/api/v1/excel/sync`). Every edit checks:
  1. Immutable primary key exists
  2. Column is explicitly editable (passwords, hashes, PKs, read-only logs are rejected)
  3. Value passes strict enum validation
  4. Editor holds required RBAC role
  5. Record `row_version` matches the Excel baseline stored in hidden `_SyncMeta`; mismatches log an `OPEN` record in `excel_sync_conflicts` for admin resolution (`keep_postgres` or `apply_excel`).
