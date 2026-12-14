from fastapi import APIRouter

from app.api.v1 import admin, analytics, auth, excel, notifications, scans, threats

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(scans.router)
api_router.include_router(threats.router)
api_router.include_router(analytics.router)
api_router.include_router(notifications.router)
api_router.include_router(excel.router)
api_router.include_router(admin.router)
