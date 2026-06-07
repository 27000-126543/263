import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import settings
from backend.models import init_db
from backend.routers import auth, employee, stress, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    from backend.models import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        from backend.auth import init_default_users
        await init_default_users(db)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="企业级员工心理健康自动化监测与关怀干预系统 API",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(employee.router)
app.include_router(stress.router)
app.include_router(reports.router)

os.makedirs(settings.REPORT_DIR, exist_ok=True)
os.makedirs(settings.EXPORT_DIR, exist_ok=True)
app.mount("/reports", StaticFiles(directory=settings.REPORT_DIR), name="reports")
app.mount("/exports", StaticFiles(directory=settings.EXPORT_DIR), name="exports")


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "api_prefix": "/api"
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": "now"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.app:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
