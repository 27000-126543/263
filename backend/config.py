import os
from datetime import timedelta
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "员工心理健康监测系统"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = True
    
    BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
    DB_PATH: str = os.path.join(BASE_DIR, 'data', 'mental_health_v2.db')
    LOG_DIR: str = os.path.join(BASE_DIR, 'logs')
    REPORT_DIR: str = os.path.join(BASE_DIR, 'reports')
    EXPORT_DIR: str = os.path.join(BASE_DIR, 'exports')
    UPLOAD_DIR: str = os.path.join(BASE_DIR, 'uploads')
    
    DATABASE_URL: str = f"sqlite+aiosqlite:///{DB_PATH}"
    SYNC_DATABASE_URL: str = f"sqlite:///{DB_PATH}"
    
    SECRET_KEY: str = "your-secret-key-change-in-production-please-use-a-very-long-random-string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:3000", "*"]
    
    STRESS_LEVELS: dict = {
        'low': {'min': 0, 'max': 30, 'label': '低压'},
        'medium': {'min': 30, 'max': 60, 'label': '中压'},
        'high': {'min': 60, 'max': 85, 'label': '高压'},
        'critical': {'min': 85, 'max': 100, 'label': '危急'}
    }
    
    FIRST_CONTACT_HOURS: int = 24
    ESCALATION_INTERVAL_HOURS: int = 2
    HIGH_RISK_THRESHOLD: float = 0.20
    CONSECUTIVE_WEEKS_THRESHOLD: int = 2
    
    POOL_SIZE: int = 20
    MAX_OVERFLOW: int = 30
    
    class Config:
        env_file = ".env"


settings = Settings()

for directory in [settings.LOG_DIR, settings.REPORT_DIR, settings.EXPORT_DIR, 
                  settings.UPLOAD_DIR, os.path.dirname(settings.DB_PATH)]:
    os.makedirs(directory, exist_ok=True)
