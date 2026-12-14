import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
import sys

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.redis_client import cache_backend
from app.db.base import Base
from app.db.init_db import seed_reference_data
from app.db.session import SessionLocal, check_database_health, engine
from app.services.ml_engine import ml_engine
from app.services.model_sync import sync_trained_models_to_db
from app.workers.excel_worker import excel_reconciliation_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_reference_data(db)
        sync_trained_models_to_db(db)
    ml_engine.reload()

    stop_event = asyncio.Event()
    worker_task = asyncio.create_task(excel_reconciliation_loop(stop_event))
    try:
        yield
    finally:
        stop_event.set()
        await worker_task


settings = get_settings()
app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Powered Digital Scam Prevention and Intelligent Threat Analysis Platform",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/v1/"):
        client_ip = request.client.host if request.client else "unknown"
        bucket = f"rl:http:{client_ip}"
        if not cache_backend.check_rate_limit(bucket, limit=240, window_seconds=60):
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded; slow down requests"})
    return await call_next(request)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "database": check_database_health(),
        "redis": cache_backend.health_status(),
        "ml_engine": ml_engine.health_status(),
    }


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
