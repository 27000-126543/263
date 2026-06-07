import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler
from models import SessionLocal, SystemLog

from config import LOG_DIR


def setup_logger(name='mental_health', level=logging.INFO):
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    if logger.handlers:
        return logger
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(module)s - %(message)s'
    )
    
    log_file = os.path.join(LOG_DIR, f'{name}.log')
    file_handler = RotatingFileHandler(
        log_file, maxBytes=10*1024*1024, backupCount=30, encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger


logger = setup_logger()


def log_system_event(module: str, action: str, message: str, level: str = 'info',
                     employee_id: int = None, related_id: int = None, 
                     related_type: str = None, ip_address: str = None):
    try:
        db = SessionLocal()
        log_entry = SystemLog(
            module=module,
            action=action,
            level=level,
            message=message,
            employee_id=employee_id,
            related_id=related_id,
            related_type=related_type,
            ip_address=ip_address
        )
        db.add(log_entry)
        db.commit()
        db.close()
        
        log_method = getattr(logger, level, logger.info)
        log_method(f'[{module}] {action}: {message}')
    except Exception as e:
        logger.error(f'Failed to log system event: {e}')
