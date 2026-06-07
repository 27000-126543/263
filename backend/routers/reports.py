import os
from datetime import date, datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, func, desc
import pandas as pd

from backend.config import settings
from backend.models import (
    get_async_db, CounselingAppointment, Counselor, UserRole,
    AppointmentStatus, Employee, WeeklyReport, MonthlyReport,
    Department, TeamIntervention, StressLevel, TaskStatus,
    CareTask, StressRecord
)
from backend.auth import get_current_user, require_role
from backend.schemas import (
    CounselorResponse, AppointmentCreate, AppointmentResponse,
    WeeklyReportResponse, MonthlyReportResponse,
    PaginatedResponse, AppointmentComplete,
    TeamInterventionResponse
)
from backend.services import CounselingService
from backend.pdf_exporter import PDFExporter

router = APIRouter(prefix="/api", tags=["心理咨询与报告"])


@router.get("/counselors", response_model=List[CounselorResponse])
async def get_counselors(
    concern_type: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    service = CounselingService(db)
    counselors = await service.match_counselors(concern_type, top_n=20)
    
    result = []
    for c, score, _ in counselors:
        c_dict = CounselorResponse.model_validate(c).model_dump()
        c_dict['match_score'] = round(score, 2)
        result.append(c_dict)
    
    return result


@router.get("/counseling/appointments", response_model=PaginatedResponse)
async def get_appointments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    status: Optional[AppointmentStatus] = None,
    counselor_id: Optional[int] = None,
    employee_id: Optional[int] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    query = select(
        CounselingAppointment, Counselor, Employee
    ).join(
        Counselor, CounselingAppointment.counselor_id == Counselor.id
    ).outerjoin(
        Employee, CounselingAppointment.employee_id == Employee.id
    )
    
    if status:
        query = query.filter(CounselingAppointment.status == status)
    if counselor_id:
        query = query.filter(CounselingAppointment.counselor_id == counselor_id)
    if employee_id:
        query = query.filter(CounselingAppointment.employee_id == employee_id)
    
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    query = query.order_by(desc(CounselingAppointment.appointment_time))
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    rows = result.all()
    
    items = []
    for appt, counselor, emp in rows:
        item = AppointmentResponse.model_validate(appt).model_dump()
        item['counselor_name'] = counselor.name
        item['employee_name'] = emp.name if emp else '匿名用户'
        items.append(item)
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@router.post("/counseling/appointments", response_model=AppointmentResponse)
async def create_appointment(
    appt_create: AppointmentCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    service = CounselingService(db)
    try:
        appt = await service.create_appointment(
            concern_type=appt_create.concern_type,
            concern_description=appt_create.concern_description,
            appointment_time=appt_create.appointment_time,
            employee_id=appt_create.employee_id if not appt_create.is_anonymous else None,
            is_anonymous=appt_create.is_anonymous,
            counselor_id=appt_create.counselor_id
        )
        appt_dict = AppointmentResponse.model_validate(appt).model_dump()
        counselor_result = await db.execute(
            select(Counselor).filter(Counselor.id == appt.counselor_id)
        )
        counselor = counselor_result.scalar_one_or_none()
        if counselor:
            appt_dict['counselor_name'] = counselor.name
        return appt_dict
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/counseling/appointments/{appt_id}/confirm")
@router.patch("/counseling/appointments/{appt_id}/confirm")
async def confirm_appointment(
    appt_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    service = CounselingService(db)
    appt = await service.confirm_appointment(appt_id)
    if not appt:
        raise HTTPException(status_code=404, detail="预约不存在")
    return {"success": True, "message": "预约已确认"}


@router.post("/counseling/appointments/{appt_id}/complete")
@router.patch("/counseling/appointments/{appt_id}/complete")
async def complete_appointment(
    appt_id: int,
    data: AppointmentComplete,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    service = CounselingService(db)
    appt = await service.complete_appointment(
        appt_id,
        satisfaction_score=data.satisfaction_score,
        feedback=data.feedback,
        post_stress_score=data.post_stress_score
    )
    if not appt:
        raise HTTPException(status_code=404, detail="预约不存在")
    return {"success": True, "message": "咨询已完成"}


@router.post("/counseling/appointments/{appt_id}/cancel")
@router.patch("/counseling/appointments/{appt_id}/cancel")
async def cancel_appointment(
    appt_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    from backend.models import AppointmentStatus
    result = await db.execute(select(CounselingAppointment).filter(CounselingAppointment.id == appt_id))
    appt = result.scalar_one_or_none()
    if not appt:
        raise HTTPException(status_code=404, detail="预约不存在")
    
    appt.status = AppointmentStatus.CANCELLED
    await db.commit()
    return {"success": True, "message": "预约已取消"}


@router.get("/reports/weekly", response_model=List[WeeklyReportResponse])
async def get_weekly_reports(
    department_id: Optional[int] = None,
    limit: int = Query(12, ge=1, le=52),
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    query = select(WeeklyReport, Department).outerjoin(
        Department, WeeklyReport.department_id == Department.id
    )
    if department_id:
        query = query.filter(WeeklyReport.department_id == department_id)
    query = query.order_by(desc(WeeklyReport.week_start)).limit(limit)
    
    result = await db.execute(query)
    rows = result.all()
    
    reports = []
    for report, dept in rows:
        r_dict = {c.name: getattr(report, c.name) for c in report.__table__.columns}
        r_dict['department_name'] = dept.name if dept else '全体'
        reports.append(WeeklyReportResponse.model_validate(r_dict))
    return reports


@router.get("/reports/monthly", response_model=List[MonthlyReportResponse])
async def get_monthly_reports(
    limit: int = Query(12, ge=1, le=24),
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    query = select(MonthlyReport).order_by(
        desc(MonthlyReport.year), desc(MonthlyReport.month)
    ).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/reports/weekly/generate")
async def generate_weekly_report(
    week_start: Optional[date] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    if week_start is None:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    
    dept_result = await db.execute(select(Department))
    departments = dept_result.scalars().all()
    
    reports = []
    pdf_exporter = PDFExporter()
    
    for dept in departments:
        dept_emps = await db.execute(
            select(Employee.id).filter(
                and_(Employee.department_id == dept.id, Employee.is_active == True)
            )
        )
        emp_ids = [row[0] for row in dept_emps.all()]
        
        stress_result = await db.execute(
            select(StressRecord).filter(
                and_(StressRecord.employee_id.in_(emp_ids),
                     StressRecord.date >= week_start,
                     StressRecord.date <= week_end)
            )
        )
        stress_records = stress_result.scalars().all()
        
        avg_score = sum(sr.stress_score for sr in stress_records) / len(stress_records) if stress_records else 0
        
        report_data = {
            'week_start': week_start.isoformat(),
            'week_end': week_end.isoformat(),
            'total_employees': len(emp_ids),
            'avg_stress_score': round(avg_score, 2),
            'low_count': sum(1 for sr in stress_records if sr.stress_level == StressLevel.LOW),
            'medium_count': sum(1 for sr in stress_records if sr.stress_level == StressLevel.MEDIUM),
            'high_count': sum(1 for sr in stress_records if sr.stress_level == StressLevel.HIGH),
            'critical_count': sum(1 for sr in stress_records if sr.stress_level == StressLevel.CRITICAL),
        }
        high_risk = report_data['high_count'] + report_data['critical_count']
        report_data['high_risk_ratio'] = high_risk / len(stress_records) if stress_records else 0
        
        care_result = await db.execute(
            select(CareTask).filter(
                and_(CareTask.employee_id.in_(emp_ids),
                     CareTask.created_at >= datetime.combine(week_start, datetime.min.time()),
                     CareTask.created_at <= datetime.combine(week_end, datetime.max.time()))
            )
        )
        care_tasks = care_result.scalars().all()
        completed = sum(1 for t in care_tasks if t.status == TaskStatus.COMPLETED)
        report_data['intervention_completion_rate'] = completed / len(care_tasks) if care_tasks else 1.0
        
        pdf_path = pdf_exporter.generate_weekly_report_pdf(report_data, dept.name)
        
        report = WeeklyReport(
            week_start=week_start, week_end=week_end, department_id=dept.id,
            avg_stress_score=round(avg_score, 2),
            low_stress_count=report_data['low_count'],
            medium_stress_count=report_data['medium_count'],
            high_stress_count=report_data['high_count'],
            critical_stress_count=report_data['critical_count'],
            high_risk_ratio=round(report_data['high_risk_ratio'], 4),
            intervention_completion_rate=round(report_data['intervention_completion_rate'], 4),
            total_employees=len(emp_ids),
            report_data=str(report_data),
            pdf_path=pdf_path
        )
        db.add(report)
        reports.append(report)
    
    await db.commit()
    return {"success": True, "message": f"生成了{len(reports)}份周报告", "count": len(reports)}


@router.post("/reports/monthly/generate")
async def generate_monthly_report(
    year: Optional[int] = None, month: Optional[int] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    if year is None or month is None:
        today = date.today()
        if today.month == 1:
            year, month = today.year - 1, 12
        else:
            year, month = today.year, today.month - 1
    
    start_date = date(year, month, 1)
    end_date = date(year, month + 1, 1) - timedelta(days=1) if month < 12 else date(year + 1, 1, 1) - timedelta(days=1)
    
    stress_result = await db.execute(
        select(StressRecord).filter(
            and_(StressRecord.date >= start_date, StressRecord.date <= end_date)
        )
    )
    stress_records = stress_result.scalars().all()
    avg_stress = sum(sr.stress_score for sr in stress_records) / len(stress_records) if stress_records else 0
    
    appt_result = await db.execute(
        select(CounselingAppointment).filter(
            and_(CounselingAppointment.status == AppointmentStatus.COMPLETED,
                 CounselingAppointment.appointment_time >= datetime.combine(start_date, datetime.min.time()),
                 CounselingAppointment.appointment_time <= datetime.combine(end_date, datetime.max.time()))
        )
    )
    appointments = appt_result.scalars().all()
    
    satisfaction_scores = [a.satisfaction_score for a in appointments if a.satisfaction_score]
    avg_satisfaction = sum(satisfaction_scores) / len(satisfaction_scores) if satisfaction_scores else 0
    
    downgrade_count = 0
    appt_with_post = [a for a in appointments if a.post_stress_score and a.employee_id]
    for a in appt_with_post:
        pre_stress = await db.execute(
            select(StressRecord).filter(
                and_(StressRecord.employee_id == a.employee_id,
                     StressRecord.date <= a.appointment_time.date(),
                     StressRecord.date >= a.appointment_time.date() - timedelta(days=7))
            ).order_by(desc(StressRecord.date)).limit(1)
        )
        pre = pre_stress.scalar_one_or_none()
        if pre and a.post_stress_score < pre.stress_score:
            downgrade_count += 1
    downgrade_rate = downgrade_count / len(appt_with_post) if appt_with_post else 0
    
    interventions_result = await db.execute(
        select(func.count(CareTask.id)).filter(
            and_(CareTask.created_at >= datetime.combine(start_date, datetime.min.time()),
                 CareTask.created_at <= datetime.combine(end_date, datetime.max.time()))
        )
    )
    total_interventions = interventions_result.scalar() or 0
    
    report_data = {
        'year': year, 'month': month,
        'avg_stress_score': round(avg_stress, 2),
        'stress_downgrade_rate': round(downgrade_rate, 4),
        'avg_satisfaction_score': round(avg_satisfaction, 2),
        'total_interventions': total_interventions,
        'total_counseling_sessions': len(appointments),
    }
    
    pdf_exporter = PDFExporter()
    pdf_path = pdf_exporter.generate_monthly_report_pdf(report_data)
    
    report = MonthlyReport(
        year=year, month=month,
        avg_stress_score=round(avg_stress, 2),
        stress_downgrade_rate=round(downgrade_rate, 4),
        avg_satisfaction_score=round(avg_satisfaction, 2),
        turnover_rate=0,
        total_interventions=total_interventions,
        total_counseling_sessions=len(appointments),
        report_data=str(report_data),
        pdf_path=pdf_path
    )
    db.add(report)
    await db.commit()
    
    return {"success": True, "message": f"{year}年{month}月报告生成成功", "report_id": report.id}


@router.get("/reports/{report_id}/download-pdf")
@router.get("/reports/weekly/{report_id}/pdf")
@router.get("/reports/monthly/{report_id}/pdf")
async def download_report_pdf(
    report_id: int,
    report_type: str = Query("weekly", enum=["weekly", "monthly"]),
    request: Request = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    # 根据请求路径自动判断报告类型
    if request and "/weekly/" in str(request.url):
        report_type = "weekly"
    elif request and "/monthly/" in str(request.url):
        report_type = "monthly"
    
    if report_type == "weekly":
        result = await db.execute(select(WeeklyReport).filter(WeeklyReport.id == report_id))
        report = result.scalar_one_or_none()
    else:
        result = await db.execute(select(MonthlyReport).filter(MonthlyReport.id == report_id))
        report = result.scalar_one_or_none()
    
    if not report or not report.pdf_path or not os.path.exists(report.pdf_path):
        raise HTTPException(status_code=404, detail="报告文件不存在")
    
    filename = os.path.basename(report.pdf_path)
    return FileResponse(report.pdf_path, media_type="application/pdf", filename=filename)


@router.get("/exports/interventions")
@router.get("/reports/interventions/export")
async def export_interventions(
    format: str = Query("excel", enum=["excel", "pdf"]),
    employee_no: Optional[str] = None,
    department_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    stress_level: Optional[StressLevel] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    query = select(
        CareTask, Employee, Department, StressRecord
    ).join(Employee, CareTask.employee_id == Employee.id
    ).outerjoin(Department, Employee.department_id == Department.id
    ).outerjoin(StressRecord, CareTask.stress_record_id == StressRecord.id)
    
    if employee_no:
        query = query.filter(Employee.employee_no.like(f"%{employee_no}%"))
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    if start_date:
        query = query.filter(CareTask.created_at >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        query = query.filter(CareTask.created_at <= datetime.combine(end_date, datetime.max.time()))
    if stress_level:
        query = query.filter(StressRecord.stress_level == stress_level)
    
    result = await db.execute(query)
    rows = result.all()
    
    records = []
    for task, emp, dept, sr in rows:
        records.append({
            '任务ID': task.id, '员工工号': emp.employee_no, '员工姓名': emp.name,
            '部门': dept.name if dept else '', '职位': emp.position,
            '压力指数': sr.stress_score if sr else '',
            '压力等级': sr.stress_level.value if sr else '',
            '任务标题': task.task_title, '状态': task.status.value,
            '优先级': task.priority,
            '分配时间': task.assigned_at.strftime('%Y-%m-%d %H:%M:%S') if task.assigned_at else '',
            '首次联系': '是' if task.is_first_contact_made else '否',
            '完成时间': task.completed_at.strftime('%Y-%m-%d %H:%M:%S') if task.completed_at else '',
            '结果': task.outcome or ''
        })
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    if format == "excel":
        filename = f'intervention_export_{timestamp}.xlsx'
        filepath = os.path.join(settings.EXPORT_DIR, filename)
        if records:
            pd.DataFrame(records).to_excel(filepath, index=False, engine='openpyxl')
        else:
            pd.DataFrame({'提示': ['无符合条件的数据']}).to_excel(filepath, index=False, engine='openpyxl')
        return FileResponse(filepath, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", filename=filename)
    else:
        pdf_exporter = PDFExporter()
        pdf_path = pdf_exporter.generate_intervention_export_pdf(records)
        return FileResponse(pdf_path, media_type="application/pdf", filename=os.path.basename(pdf_path))


@router.get("/team-interventions", response_model=List[TeamInterventionResponse])
async def get_team_interventions(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    query = select(TeamIntervention, Department).join(
        Department, TeamIntervention.department_id == Department.id
    )
    if status:
        query = query.filter(TeamIntervention.status == status)
    query = query.order_by(desc(TeamIntervention.triggered_date))
    
    result = await db.execute(query)
    rows = result.all()
    
    interventions = []
    for ti, dept in rows:
        ti_dict = TeamInterventionResponse.model_validate(ti).model_dump()
        ti_dict['department_name'] = dept.name
        if ti.approver_id:
            emp_result = await db.execute(select(Employee).filter(Employee.id == ti.approver_id))
            approver = emp_result.scalar_one_or_none()
            ti_dict['approver_name'] = approver.name if approver else ''
        interventions.append(ti_dict)
    return interventions
