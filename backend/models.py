from datetime import datetime, date
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Date, Boolean, ForeignKey, Text, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
import enum

from backend.config import settings

Base = declarative_base()


class StressLevel(str, enum.Enum):
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    CRITICAL = 'critical'


class TaskStatus(str, enum.Enum):
    PENDING = 'pending'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    ESCALATED = 'escalated'
    CANCELLED = 'cancelled'


class AppointmentStatus(str, enum.Enum):
    PENDING = 'pending'
    CONFIRMED = 'confirmed'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    NO_SHOW = 'no_show'


class ApprovalStatus(str, enum.Enum):
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'


class UserRole(str, enum.Enum):
    ADMIN = 'admin'
    HR = 'hr'
    EAP_SPECIALIST = 'eap'
    DEPT_MANAGER = 'manager'
    EMPLOYEE = 'employee'


class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    role = Column(Enum(UserRole), default=UserRole.EMPLOYEE)
    is_active = Column(Boolean, default=True)
    employee_id = Column(Integer, ForeignKey('employees.id'))
    created_at = Column(DateTime, default=datetime.now)
    last_login = Column(DateTime)
    
    employee = relationship('Employee', foreign_keys=[employee_id])


class Department(Base):
    __tablename__ = 'departments'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    manager_id = Column(Integer, ForeignKey('employees.id'))
    created_at = Column(DateTime, default=datetime.now)
    
    employees = relationship('Employee', back_populates='department_obj', foreign_keys='Employee.department_id')
    manager = relationship('Employee', foreign_keys=[manager_id])


class Employee(Base):
    __tablename__ = 'employees'
    
    id = Column(Integer, primary_key=True)
    employee_no = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    gender = Column(String(10))
    age = Column(Integer)
    department_id = Column(Integer, ForeignKey('departments.id'))
    position = Column(String(100))
    hire_date = Column(Date)
    phone = Column(String(20))
    email = Column(String(100))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    
    department_obj = relationship('Department', back_populates='employees', foreign_keys=[department_id])
    attendances = relationship('Attendance', back_populates='employee')
    performances = relationship('Performance', back_populates='employee')
    leave_records = relationship('LeaveRecord', back_populates='employee')
    tickets = relationship('Ticket', back_populates='employee')
    stress_records = relationship('StressRecord', back_populates='employee')
    care_tasks = relationship('CareTask', back_populates='employee')
    appointments = relationship('CounselingAppointment', back_populates='employee')


class EAPSpecialist(Base):
    __tablename__ = 'eap_specialists'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    employee_no = Column(String(50), unique=True, nullable=False)
    phone = Column(String(20))
    email = Column(String(100))
    specializations = Column(String(500))
    is_active = Column(Boolean, default=True)
    current_caseload = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)
    
    care_tasks = relationship('CareTask', back_populates='specialist')


class Counselor(Base):
    __tablename__ = 'counselors'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    license_no = Column(String(50), unique=True)
    specializations = Column(String(500))
    years_of_experience = Column(Integer)
    rating = Column(Float, default=5.0)
    availability = Column(String(500))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    
    appointments = relationship('CounselingAppointment', back_populates='counselor')


class Attendance(Base):
    __tablename__ = 'attendances'
    
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey('employees.id'), nullable=False)
    date = Column(Date, nullable=False)
    check_in = Column(DateTime)
    check_out = Column(DateTime)
    work_hours = Column(Float)
    is_late = Column(Boolean, default=False)
    is_early_leave = Column(Boolean, default=False)
    is_absent = Column(Boolean, default=False)
    overtime_hours = Column(Float, default=0)
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)
    
    employee = relationship('Employee', back_populates='attendances')


class Performance(Base):
    __tablename__ = 'performances'
    
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey('employees.id'), nullable=False)
    period = Column(String(20), nullable=False)
    score = Column(Float, nullable=False)
    kpi_completion_rate = Column(Float)
    project_count = Column(Integer)
    task_completion_rate = Column(Float)
    quality_score = Column(Float)
    peer_rating = Column(Float)
    comments = Column(Text)
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)
    
    employee = relationship('Employee', back_populates='performances')


class LeaveRecord(Base):
    __tablename__ = 'leave_records'
    
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey('employees.id'), nullable=False)
    leave_type = Column(String(50), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    days = Column(Float, nullable=False)
    reason = Column(Text)
    status = Column(String(20))
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)
    
    employee = relationship('Employee', back_populates='leave_records')


class Ticket(Base):
    __tablename__ = 'tickets'
    
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey('employees.id'), nullable=False)
    ticket_no = Column(String(50), unique=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    priority = Column(String(20))
    status = Column(String(20))
    created_date = Column(Date)
    resolved_date = Column(Date)
    resolution_hours = Column(Float)
    sentiment_score = Column(Float)
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)
    
    employee = relationship('Employee', back_populates='tickets')


class StressRecord(Base):
    __tablename__ = 'stress_records'
    
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey('employees.id'), nullable=False)
    date = Column(Date, nullable=False)
    stress_score = Column(Float, nullable=False)
    stress_level = Column(Enum(StressLevel), nullable=False)
    attendance_factor = Column(Float, default=0)
    performance_factor = Column(Float, default=0)
    leave_factor = Column(Float, default=0)
    ticket_factor = Column(Float, default=0)
    overtime_factor = Column(Float, default=0)
    historical_trend_factor = Column(Float, default=0)
    factors_detail = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    
    employee = relationship('Employee', back_populates='stress_records')


class CareTask(Base):
    __tablename__ = 'care_tasks'
    
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey('employees.id'), nullable=False)
    specialist_id = Column(Integer, ForeignKey('eap_specialists.id'))
    stress_record_id = Column(Integer, ForeignKey('stress_records.id'))
    task_title = Column(String(200), nullable=False)
    description = Column(Text)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING)
    priority = Column(String(20), default='high')
    first_contact_deadline = Column(DateTime)
    is_first_contact_made = Column(Boolean, default=False)
    first_contact_time = Column(DateTime)
    assigned_at = Column(DateTime, default=datetime.now)
    completed_at = Column(DateTime)
    escalated_count = Column(Integer, default=0)
    last_escalated_at = Column(DateTime)
    intervention_notes = Column(Text)
    outcome = Column(String(200))
    created_at = Column(DateTime, default=datetime.now)
    
    employee = relationship('Employee', back_populates='care_tasks')
    specialist = relationship('EAPSpecialist', back_populates='care_tasks')
    stress_record = relationship('StressRecord')


class CounselingAppointment(Base):
    __tablename__ = 'counseling_appointments'
    
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey('employees.id'))
    counselor_id = Column(Integer, ForeignKey('counselors.id'), nullable=False)
    anonymous_token = Column(String(100), unique=True)
    appointment_time = Column(DateTime, nullable=False)
    duration_minutes = Column(Integer, default=60)
    concern_type = Column(String(100))
    concern_description = Column(Text)
    status = Column(Enum(AppointmentStatus), default=AppointmentStatus.PENDING)
    match_score = Column(Float)
    satisfaction_score = Column(Integer)
    feedback = Column(Text)
    post_stress_score = Column(Float)
    reminder_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    
    employee = relationship('Employee', back_populates='appointments')
    counselor = relationship('Counselor', back_populates='appointments')


class WeeklyReport(Base):
    __tablename__ = 'weekly_reports'
    
    id = Column(Integer, primary_key=True)
    week_start = Column(Date, nullable=False)
    week_end = Column(Date, nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id'))
    avg_stress_score = Column(Float)
    low_stress_count = Column(Integer, default=0)
    medium_stress_count = Column(Integer, default=0)
    high_stress_count = Column(Integer, default=0)
    critical_stress_count = Column(Integer, default=0)
    high_risk_ratio = Column(Float)
    intervention_completion_rate = Column(Float)
    total_employees = Column(Integer)
    report_data = Column(Text)
    pdf_path = Column(String(500))
    excel_path = Column(String(500))
    created_at = Column(DateTime, default=datetime.now)
    
    department = relationship('Department')


class TeamIntervention(Base):
    __tablename__ = 'team_interventions'
    
    id = Column(Integer, primary_key=True)
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)
    triggered_date = Column(Date, nullable=False)
    high_risk_ratio = Column(Float)
    consecutive_weeks = Column(Integer)
    intervention_type = Column(String(100))
    activity_plan = Column(Text)
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING)
    approver_id = Column(Integer, ForeignKey('employees.id'))
    approved_at = Column(DateTime)
    approval_comments = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    
    department = relationship('Department')
    approver = relationship('Employee')


class MonthlyReport(Base):
    __tablename__ = 'monthly_reports'
    
    id = Column(Integer, primary_key=True)
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    avg_stress_score = Column(Float)
    stress_downgrade_rate = Column(Float)
    avg_satisfaction_score = Column(Float)
    turnover_rate = Column(Float)
    total_interventions = Column(Integer)
    total_counseling_sessions = Column(Integer)
    report_data = Column(Text)
    pdf_path = Column(String(500))
    created_at = Column(DateTime, default=datetime.now)


class SystemLog(Base):
    __tablename__ = 'system_logs'
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.now)
    module = Column(String(100))
    action = Column(String(100))
    level = Column(String(20), default='info')
    message = Column(Text)
    employee_id = Column(Integer, ForeignKey('employees.id'))
    user_id = Column(Integer, ForeignKey('users.id'))
    related_id = Column(Integer)
    related_type = Column(String(50))
    ip_address = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)
    
    employee = relationship('Employee')
    user = relationship('User')


sync_engine = create_engine(
    settings.SYNC_DATABASE_URL,
    pool_size=settings.POOL_SIZE,
    max_overflow=settings.MAX_OVERFLOW,
    pool_recycle=3600
)

async_engine = create_async_engine(
    settings.DATABASE_URL,
    pool_recycle=3600
)

SyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)
AsyncSessionLocal = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)


def init_db():
    Base.metadata.create_all(bind=sync_engine)


def get_sync_db():
    db = SyncSessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_db():
    async with AsyncSessionLocal() as session:
        yield session
