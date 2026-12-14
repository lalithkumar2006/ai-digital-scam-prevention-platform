# Installation & Production Deployment Guide

## 1. Local Installation (Windows / Linux / macOS)

### Prerequisites
- Python 3.11+
- Node.js 20+ / npm
- PostgreSQL 15+ (database `digital_scam_prevention_db`)
- Redis 7+ (optional in development if `USE_IN_MEMORY_CACHE_FALLBACK=true`; recommended in production)

### Step-by-Step Local Setup
1. **Clone & configure `.env`**:
   ```bash
   git clone https://github.com/lalithkumar2006/ai-digital-scam-prevention-platform.git
   cd ai-digital-scam-prevention-platform
   cp .env.example .env
   ```
2. **Create PostgreSQL Database**:
   ```sql
   CREATE DATABASE digital_scam_prevention_db;
   ```
3. **Install Backend Dependencies & Train ML Models**:
   ```bash
   python -m venv .venv
   # Activate venv, then:
   pip install -r backend/requirements.txt
   python ml_models/training/train_all.py
   ```
4. **Apply Alembic Migrations & Bootstrap Admin**:
   ```bash
   cd backend
   alembic upgrade head
   python ../scripts/seed_admin.py
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
5. **Install & Run Frontend**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## 2. Production Deployment Architecture (Cloudflare + Container Backend)

Because Cloudflare Pages serves static SPA assets (React + Vite `dist/`) rather than long-running Python ASGI servers with scikit-learn/XGBoost/OpenCV binaries, the recommended production topology is:

1. **Frontend (Cloudflare Pages)**:
   - Connect GitHub repository `lalithkumar2006/ai-digital-scam-prevention-platform`
   - Production branch: `main`
   - Build command: `cd frontend && npm install && npm run build`
   - Build output directory: `frontend/dist`
   - Environment variable: `VITE_API_BASE_URL=https://api.<your-domain>/api/v1`
2. **Backend (Container Hosting: Render / Railway / Fly.io / Cloud Run / VPS Docker)**:
   - Build from `docker/backend.Dockerfile`
   - Inject production `.env` secrets (`DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `BACKEND_CORS_ORIGINS=https://<pages-domain>`, Threat Intel API keys, Microsoft Graph OAuth credentials)
3. **Managed PostgreSQL & Managed Redis**:
   - Neon / Supabase / Railway / Render Managed PostgreSQL (`digital_scam_prevention_db`)
   - Upstash / Managed Redis for JWT revocation, API rate limits, and Threat Intel TTL caching
4. **Cloudflare DNS, SSL/TLS & WAF**:
   - Point custom frontend & `api.` CNAME records through Cloudflare DNS (Proxied / Full Strict TLS)
   - Enable Cloudflare WAF rate-limiting and DDoS rules on `/api/v1/auth/*` and `/api/v1/scans/*`.
