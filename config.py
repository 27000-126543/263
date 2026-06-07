import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'data', 'mental_health.db')
LOG_DIR = os.path.join(BASE_DIR, 'logs')
REPORT_DIR = os.path.join(BASE_DIR, 'reports')
EXPORT_DIR = os.path.join(BASE_DIR, 'exports')

for directory in [LOG_DIR, REPORT_DIR, EXPORT_DIR, os.path.dirname(DB_PATH)]:
    os.makedirs(directory, exist_ok=True)

DATABASE_URL = f'sqlite:///{DB_PATH}'

STRESS_LEVELS = {
    'low': {'min': 0, 'max': 30, 'label': '低压'},
    'medium': {'min': 30, 'max': 60, 'label': '中压'},
    'high': {'min': 60, 'max': 85, 'label': '高压'},
    'critical': {'min': 85, 'max': 100, 'label': '危急'}
}

FIRST_CONTACT_HOURS = 24
ESCALATION_INTERVAL_HOURS = 2
HIGH_RISK_THRESHOLD = 0.20
CONSECUTIVE_WEEKS_THRESHOLD = 2

EAP_SPECIALIZATIONS = [
    '焦虑障碍', '抑郁障碍', '职场压力', '人际关系',
    '睡眠问题', '家庭婚姻', '职业倦怠', '危机干预'
]
