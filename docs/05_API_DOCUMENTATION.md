# REST API Documentation (`/api/v1`)

Interactive OpenAPI / Swagger UI is served automatically by FastAPI at `/docs` and ReDoc at `/redoc`.

## 1. Authentication & Profile
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Public | Register a new `user`, hash password with bcrypt, enqueue Sheet 1 `Users` Excel outbox |
| `POST` | `/api/v1/auth/login` | Public | Authenticate credentials, return JWT access & refresh tokens |
| `POST` | `/api/v1/auth/refresh` | Public | Rotate refresh token (revokes previous JTI in Redis) |
| `POST` | `/api/v1/auth/logout` | Public | Revoke active refresh token |
| `GET` | `/api/v1/auth/me` | Bearer JWT | Get authenticated user profile & roles |
| `PUT` | `/api/v1/auth/me` | Bearer JWT | Update full name or password; syncs to Excel outbox |

## 2. Scam Scanning & History
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/scans/url` | Bearer JWT | Phishing / malicious URL assessment |
| `POST` | `/api/v1/scans/message` | Bearer JWT | SMS scam & smishing assessment |
| `POST` | `/api/v1/scans/email` | Bearer JWT | Email phishing & header check |
| `POST` | `/api/v1/scans/job` | Bearer JWT | Fake job offer detection |
| `POST` | `/api/v1/scans/investment` | Bearer JWT | Investment & crypto scam analysis |
| `POST` | `/api/v1/scans/phone` | Bearer JWT | Phone number E.164 & vishing analysis |
| `POST` | `/api/v1/scans/shopping` | Bearer JWT | Online shopping fraud analysis |
| `POST` | `/api/v1/scans/qr` | Bearer JWT | Multipart QR image decode (OpenCV) or payload inspection |
| `GET` | `/api/v1/scans/history` | Bearer JWT | Paginated scan history (`scan_type`, `classification`, `search`) |
| `GET` | `/api/v1/scans/{scan_id}` | Bearer JWT | Fetch full structured report for a single scan |

## 3. Threats, Reports, Analytics & Notifications
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/threats` | Bearer JWT | Search & filter PostgreSQL IOCs |
| `GET` | `/api/v1/threats/{id}` | Bearer JWT | Inspect IOC details & correlated attributes |
| `GET` | `/api/v1/threat-reports` | Bearer JWT | List submitted scam reports |
| `POST` | `/api/v1/threat-reports` | Bearer JWT | Submit new community threat report |
| `GET` | `/api/v1/analytics/dashboard` | Bearer JWT | Aggregate counts, category distribution, recent scans |
| `GET` | `/api/v1/analytics/trends` | Bearer JWT | Time-series classification trend (`days=14`) |
| `GET` | `/api/v1/notifications` | Bearer JWT | Paginated security notifications |
| `PATCH` | `/api/v1/notifications/{id}/read` | Bearer JWT | Mark notification read |
| `POST` | `/api/v1/notifications/read-all` | Bearer JWT | Mark all unread notifications read |

## 4. Excel Bidirectional Synchronization
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/excel/connect` | Admin | Generate Microsoft OAuth 2.0 authorization URL |
| `GET` | `/api/v1/excel/oauth/callback` | Public (State-verified) | Exchange Microsoft OAuth code and upload initial workbook |
| `GET` | `/api/v1/excel/status` | Admin / Analyst | Connection state, outbox count, conflicts, last sync |
| `POST` | `/api/v1/excel/generate` | Admin | Generate formatted 11-sheet `.xlsx` from PostgreSQL |
| `POST` | `/api/v1/excel/rebuild` | Admin | Full workbook rebuild and outbox drain |
| `GET` | `/api/v1/excel/download` | Admin / Analyst | Download `Digital_Scam_Prevention_Database.xlsx` snapshot |
| `POST` | `/api/v1/excel/sync` | Admin | Trigger immediate `bidirectional`, `pg_to_excel`, or `excel_to_pg` sync |
| `POST` | `/api/v1/excel/inbound-edit` | Bearer JWT | Validate and apply a structured Excel cell edit to PostgreSQL |
| `GET` | `/api/v1/excel/sync-logs` | Admin / Analyst | Paginated `excel_sync_logs` ledger |
| `GET` | `/api/v1/excel/conflicts` | Admin | List detected version conflicts |
| `POST` | `/api/v1/excel/conflicts/{id}/resolve` | Admin | Resolve conflict via `keep_postgres` or `apply_excel` |
| `POST` | `/api/v1/excel/webhook` | Graph Webhook | Handle Microsoft Graph `validationToken` handshake & delta sync |

## 5. Administration
- `GET /api/v1/admin/health`
- `GET /api/v1/admin/users`, `PATCH /api/v1/admin/users/{id}/status`, `PATCH /api/v1/admin/users/{id}/role`
- `GET /api/v1/admin/reports`, `PATCH /api/v1/admin/reports/{id}`
- `PATCH /api/v1/admin/threats/{id}`
- `GET /api/v1/admin/models`, `POST /api/v1/admin/models/{id}/activate`
- `GET /api/v1/admin/audit-logs`, `GET /api/v1/admin/integration-logs`
- `GET /api/v1/admin/settings`, `PUT /api/v1/admin/settings`
