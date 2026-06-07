from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr

from backend.models import StressLevel, TaskStatus, AppointmentStatus, UserRole


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    username: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str]
    full_name: Optional[str]
    role: UserRole
    is_active: bool
    employee_id: Optional[int]
    
    class Config:
        from_attributes = True


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6)


class DepartmentBase(BaseModel):
    name: str
    manager_id: Optional[int] = None


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentResponse(DepartmentBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class EmployeeBase(BaseModel):
    employee_no: str
    name: str
    gender: Optional[str] = None
    age: Optional[int] = None
    department_id: Optional[int] = None
    position: Optional[str] = None
    hire_date: Optional[date] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    is_active: bool = True


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = None
    department_id: Optional[int] = None
    position: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    is_active: Optional[bool] = None


class EmployeeResponse(EmployeeBase):
    id: int
    department_name: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class EmployeeDetailResponse(EmployeeResponse):
    latest_stress_score: Optional[float] = None
    latest_stress_level: Optional[StressLevel] = None
    active_tasks_count: int = 0


class StressRecordResponse(BaseModel):
    id: int
    employee_id: int
    employee_name: Optional[str] = None
    employee_no: Optional[str] = None
    department_name: Optional[str] = None
    date: date
    stress_score: float
    stress_level: StressLevel
    attendance_factor: float
    performance_factor: float
    leave_factor: float
    ticket_factor: float
    historical_trend_factor: float
    created_at: datetime
    
    class Config:
        from_attributes = True


class CareTaskBase(BaseModel):
    employee_id: Optional[int] = None
    task_title: Optional[str] = None
    description: Optional[str] = None
    priority: str = "high"
    reason: Optional[str] = None


class CareTaskCreate(CareTaskBase):
    pass


class CareTaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None
    is_first_contact_made: Optional[bool] = None
    intervention_notes: Optional[str] = None
    outcome: Optional[str] = None


class CareTaskResponse(BaseModel):
    id: int
    employee_id: int
    employee_name: Optional[str] = None
    employee_no: Optional[str] = None
    department_name: Optional[str] = None
    specialist_id: Optional[int] = None
    specialist_name: Optional[str] = None
    task_title: str
    description: Optional[str]
    status: TaskStatus
    priority: str
    first_contact_deadline: Optional[datetime]
    is_first_contact_made: bool
    first_contact_time: Optional[datetime]
    assigned_at: datetime
    completed_at: Optional[datetime]
    escalated_count: int
    last_escalated_at: Optional[datetime]
    outcome: Optional[str]
    stress_score: Optional[float] = None
    stress_level: Optional[StressLevel] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class CounselorResponse(BaseModel):
    id: int
    name: str
    license_no: Optional[str]
    specializations: Optional[str]
    years_of_experience: Optional[int]
    rating: float
    availability: Optional[str]
    is_active: bool
    match_score: Optional[float] = None
    
    class Config:
        from_attributes = True


class AppointmentCreate(BaseModel):
    concern_type: Optional[str] = None
    concern_description: Optional[str] = None
    appointment_time: Optional[datetime] = None
    counselor_id: Optional[int] = None
    is_anonymous: bool = True
    employee_id: Optional[int] = None


class AppointmentResponse(BaseModel):
    id: int
    employee_id: Optional[int]
    employee_name: Optional[str] = None
    counselor_id: int
    counselor_name: Optional[str] = None
    anonymous_token: Optional[str]
    appointment_time: datetime
    duration_minutes: int
    concern_type: Optional[str]
    concern_description: Optional[str]
    status: AppointmentStatus
    match_score: Optional[float]
    satisfaction_score: Optional[int]
    feedback: Optional[str]
    post_stress_score: Optional[float]
    reminder_sent: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class AppointmentComplete(BaseModel):
    satisfaction_score: Optional[int] = Field(None, ge=1, le=5)
    feedback: Optional[str] = None
    post_stress_score: Optional[float] = None


class WeeklyReportResponse(BaseModel):
    id: int
    week_start: date
    week_end: date
    department_id: Optional[int]
    department_name: Optional[str]
    avg_stress_score: Optional[float]
    low_stress_count: int
    medium_stress_count: int
    high_stress_count: int
    critical_stress_count: int
    high_risk_ratio: Optional[float]
    intervention_completion_rate: Optional[float]
    total_employees: int
    pdf_path: Optional[str]
    excel_path: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class MonthlyReportResponse(BaseModel):
    id: int
    year: int
    month: int
    avg_stress_score: Optional[float]
    stress_downgrade_rate: Optional[float]
    avg_satisfaction_score: Optional[float]
    turnover_rate: Optional[float]
    total_interventions: int
    total_counseling_sessions: int
    pdf_path: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_employees: int
    avg_stress_score: float
    high_risk_count: int
    high_risk_ratio: float
    active_tasks: int
    pending_appointments: int
    completed_interventions_this_week: int
    stress_trend: List[Dict[str, Any]]
    department_stats: List[Dict[str, Any]]
    level_distribution: Dict[str, int]


class TeamInterventionResponse(BaseModel):
    id: int
    department_id: int
    department_name: Optional[str]
    triggered_date: date
    high_risk_ratio: float
    consecutive_weeks: int
    intervention_type: str
    activity_plan: Optional[str]
    status: str
    approver_name: Optional[str]
    approved_at: Optional[datetime]
    approval_comments: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


class StressCalculateRequest(BaseModel):
    employee_ids: Optional[List[int]] = None
    target_date: Optional[date] = None
    all_employees: bool = True


class CSVImportResponse(BaseModel):
    success: bool
    message: str
    imported_count: int
    failed_count: int
    errors: List[str] = []


class GenerateReportRequest(BaseModel):
    report_type: str
    department_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    year: Optional[int] = None
    month: Optional[int] = None


class SystemLogResponse(BaseModel):
    id: int
    timestamp: datetime
    module: str
    action: str
    level: str
    message: str
    employee_id: Optional[int]
    user_id: Optional[int]
    related_id: Optional[int]
    related_type: Optional[str]
    ip_address: Optional[str]
    
    class Config:
        from_attributes = True
