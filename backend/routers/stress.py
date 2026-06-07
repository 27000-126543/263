from datetime import date, datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, func, desc

from backend.models import (
    get_async_db, StressRecord, Employee, Department, UserRole,
    StressLevel, CareTask, TaskStatus, EAPSpecialist
)
from backend.auth import get_current_user, require_role
from backend.schemas import (
    StressRecordResponse, PaginatedResponse, CareTaskResponse,
    CareTaskCreate, CareTaskUpdate, DashboardStats
)
from backend.services import StressCalculator, CareTaskService

router = APIRouter(prefix="/api", tags=["压力与关怀"])


@router.post("/stress/calculate")
async def calculate_stress(
    target_date: Optional[date] = None,
    all_employees: bool = True,
    employee_ids: Optional[List[int]] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR, UserRole.EAP_SPECIALIST))
):
    if target_date is None:
        target_date = date.today()
    
    calculator = StressCalculator(db)
    
    if all_employees:
        records = await calculator.calculate_all(target_date)
    elif employee_ids:
        records = []
        for emp_id in employee_ids:
            record = await calculator.calculate_for_employee(emp_id, target_date)
            records.append(record)
    else:
        raise HTTPException(status_code=400, detail="请指定计算范围")
    
    return {
        "success": True,
        "message": f"压力指数计算完成，共{len(records)}条",
        "count": len(records),
        "target_date": target_date
    }


@router.get("/stress/records", response_model=PaginatedResponse)
async def get_stress_records(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    employee_id: Optional[int] = None,
    department_id: Optional[int] = None,
    stress_level: Optional[StressLevel] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    query = select(StressRecord, Employee, Department).join(
        Employee, StressRecord.employee_id == Employee.id
    ).outerjoin(
        Department, Employee.department_id == Department.id
    )
    
    if employee_id:
        query = query.filter(StressRecord.employee_id == employee_id)
    
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    
    if stress_level:
        query = query.filter(StressRecord.stress_level == stress_level)
    
    if start_date:
        query = query.filter(StressRecord.date >= start_date)
    
    if end_date:
        query = query.filter(StressRecord.date <= end_date)
    
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    query = query.order_by(desc(StressRecord.date), desc(StressRecord.stress_score))
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    rows = result.all()
    
    items = []
    for sr, emp, dept in rows:
        item = StressRecordResponse.model_validate(sr).model_dump()
        item['employee_name'] = emp.name
        item['employee_no'] = emp.employee_no
        item['department_name'] = dept.name if dept else ''
        items.append(item)
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@router.get("/stress/ranking")
async def get_stress_ranking(
    target_date: Optional[date] = None,
    top_n: int = Query(20, ge=10, le=100),
    department_id: Optional[int] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    if target_date is None:
        target_date = date.today()
    
    query = select(
        StressRecord, Employee, Department
    ).join(
        Employee, StressRecord.employee_id == Employee.id
    ).outerjoin(
        Department, Employee.department_id == Department.id
    ).filter(
        StressRecord.date == target_date
    )
    
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    
    query = query.order_by(desc(StressRecord.stress_score)).limit(top_n)
    
    result = await db.execute(query)
    rows = result.all()
    
    ranking = []
    for i, (sr, emp, dept) in enumerate(rows, 1):
        ranking.append({
            "rank": i,
            "employee_id": emp.id,
            "employee_no": emp.employee_no,
            "employee_name": emp.name,
            "department_name": dept.name if dept else '',
            "position": emp.position,
            "stress_score": sr.stress_score,
            "stress_level": sr.stress_level.value,
            "date": sr.date
        })
    
    return ranking


@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    today = date.today()
    week_ago = today - timedelta(days=7)
    
    total_employees_result = await db.execute(
        select(func.count(Employee.id)).filter(Employee.is_active == True)
    )
    total_employees = total_employees_result.scalar() or 0
    
    latest_stress = await db.execute(
        select(StressRecord).filter(StressRecord.date <= today)
        .order_by(desc(StressRecord.date)).limit(1)
    )
    latest_record = latest_stress.scalar_one_or_none()
    target_date = latest_record.date if latest_record else today
    
    stress_today = await db.execute(
        select(StressRecord, Employee).join(Employee, StressRecord.employee_id == Employee.id)
        .filter(and_(StressRecord.date == target_date, Employee.is_active == True))
    )
    stress_rows = stress_today.all()
    
    total_scores = 0
    high_risk_count = 0
    level_dist = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
    
    for sr, _ in stress_rows:
        total_scores += sr.stress_score
        if sr.stress_level in [StressLevel.HIGH, StressLevel.CRITICAL]:
            high_risk_count += 1
        level_dist[sr.stress_level.value] = level_dist.get(sr.stress_level.value, 0) + 1
    
    avg_score = total_scores / len(stress_rows) if stress_rows else 0
    high_risk_ratio = high_risk_count / len(stress_rows) if stress_rows else 0
    
    active_tasks_result = await db.execute(
        select(func.count(CareTask.id)).filter(
            CareTask.status.in_([TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.ESCALATED])
        )
    )
    active_tasks = active_tasks_result.scalar() or 0
    
    from backend.models import CounselingAppointment, AppointmentStatus
    pending_appts_result = await db.execute(
        select(func.count(CounselingAppointment.id)).filter(
            CounselingAppointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED])
        )
    )
    pending_appointments = pending_appts_result.scalar() or 0
    
    week_start = today - timedelta(days=today.weekday())
    completed_this_week_result = await db.execute(
        select(func.count(CareTask.id)).filter(
            and_(
                CareTask.status == TaskStatus.COMPLETED,
                CareTask.completed_at >= datetime.combine(week_start, datetime.min.time())
            )
        )
    )
    completed_this_week = completed_this_week_result.scalar() or 0
    
    trend_days = 14
    trend = []
    for i in range(trend_days):
        d = today - timedelta(days=trend_days - 1 - i)
        day_result = await db.execute(
            select(func.avg(StressRecord.stress_score)).filter(StressRecord.date == d)
        )
        avg = day_result.scalar() or 0
        trend.append({"date": d.isoformat(), "avg_score": round(avg, 2)})
    
    dept_stats = []
    dept_result = await db.execute(select(Department))
    departments = dept_result.scalars().all()
    
    for dept in departments:
        dept_stress = await db.execute(
            select(StressRecord).join(Employee, StressRecord.employee_id == Employee.id)
            .filter(and_(
                Employee.department_id == dept.id,
                StressRecord.date == target_date,
                Employee.is_active == True
            ))
        )
        dept_rows = dept_stress.all()
        dept_high_risk = sum(1 for sr, in dept_rows if sr.stress_level in [StressLevel.HIGH, StressLevel.CRITICAL])
        
        dept_stats.append({
            "department_id": dept.id,
            "department_name": dept.name,
            "avg_score": round(sum(sr.stress_score for sr, in dept_rows) / len(dept_rows), 2) if dept_rows else 0,
            "high_risk_count": dept_high_risk,
            "high_risk_ratio": dept_high_risk / len(dept_rows) if dept_rows else 0,
            "total_employees": len(dept_rows)
        })
    
    return DashboardStats(
        total_employees=total_employees,
        avg_stress_score=round(avg_score, 2),
        high_risk_count=high_risk_count,
        high_risk_ratio=round(high_risk_ratio, 4),
        active_tasks=active_tasks,
        pending_appointments=pending_appointments,
        completed_interventions_this_week=completed_this_week,
        stress_trend=trend,
        department_stats=dept_stats,
        level_distribution=level_dist
    )


@router.post("/care-tasks")
async def create_care_task(
    task_data: CareTaskCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR, UserRole.EAP_SPECIALIST))
):
    from backend.models import TaskStatus
    from datetime import datetime, timedelta
    from backend.config import settings
    
    # 获取员工
    emp_result = await db.execute(select(Employee).filter(Employee.id == task_data.employee_id))
    employee = emp_result.scalar_one_or_none()
    if not employee:
        # 尝试用employee_no查找
        emp_result = await db.execute(select(Employee).filter(Employee.employee_no == str(task_data.employee_id)))
        employee = emp_result.scalar_one_or_none()
    
    if not employee:
        raise HTTPException(status_code=404, detail="员工不存在")
    
    # 获取EAP专员
    spec_result = await db.execute(
        select(EAPSpecialist).filter(EAPSpecialist.is_active == True)
        .order_by(EAPSpecialist.current_caseload.asc()).limit(1)
    )
    specialist = spec_result.scalar_one_or_none()
    
    task = CareTask(
        employee_id=employee.id,
        specialist_id=specialist.id if specialist else None,
        task_title=task_data.reason or "心理健康关怀",
        description=task_data.reason or "",
        status=TaskStatus.PENDING,
        priority=task_data.priority or "high",
        first_contact_deadline=datetime.now() + timedelta(hours=settings.FIRST_CONTACT_HOURS),
        is_first_contact_made=False,
        escalated_count=0
    )
    
    db.add(task)
    if specialist:
        specialist.current_caseload = (specialist.current_caseload or 0) + 1
    
    await db.commit()
    await db.refresh(task)
    
    return {"success": True, "message": "关怀任务创建成功", "task_id": task.id}


@router.get("/care-tasks", response_model=PaginatedResponse)
async def get_care_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    status: Optional[TaskStatus] = None,
    employee_id: Optional[int] = None,
    specialist_id: Optional[int] = None,
    priority: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    query = select(
        CareTask, Employee, Department, EAPSpecialist
    ).join(
        Employee, CareTask.employee_id == Employee.id
    ).outerjoin(
        Department, Employee.department_id == Department.id
    ).outerjoin(
        EAPSpecialist, CareTask.specialist_id == EAPSpecialist.id
    )
    
    if status:
        query = query.filter(CareTask.status == status)
    
    if employee_id:
        query = query.filter(CareTask.employee_id == employee_id)
    
    if specialist_id:
        query = query.filter(CareTask.specialist_id == specialist_id)
    
    if priority:
        query = query.filter(CareTask.priority == priority)
    
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    query = query.order_by(
        desc(CareTask.priority),
        desc(CareTask.assigned_at)
    ).offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    rows = result.all()
    
    items = []
    for task, emp, dept, spec in rows:
        item = CareTaskResponse.model_validate(task).model_dump()
        item['employee_name'] = emp.name
        item['employee_no'] = emp.employee_no
        item['department_name'] = dept.name if dept else ''
        item['specialist_name'] = spec.name if spec else ''
        
        if task.stress_record_id:
            from backend.models import StressRecord
            sr_result = await db.execute(
                select(StressRecord).filter(StressRecord.id == task.stress_record_id)
            )
            sr = sr_result.scalar_one_or_none()
            if sr:
                item['stress_score'] = sr.stress_score
                item['stress_level'] = sr.stress_level
        
        items.append(item)
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@router.post("/care-tasks/create-for-high-risk")
async def create_high_risk_tasks(
    target_date: Optional[date] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR, UserRole.EAP_SPECIALIST))
):
    if target_date is None:
        target_date = date.today()
    
    service = CareTaskService(db)
    tasks = await service.create_tasks_for_high_risk(target_date)
    
    return {
        "success": True,
        "message": f"为高危员工创建了{len(tasks)}个关怀任务",
        "count": len(tasks)
    }


@router.post("/care-tasks/{task_id}/mark-contact")
@router.patch("/care-tasks/{task_id}/mark-contact")
async def mark_first_contact(
    task_id: int,
    notes: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR, UserRole.EAP_SPECIALIST))
):
    service = CareTaskService(db)
    task = await service.mark_first_contact(task_id, notes)
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return {"success": True, "message": "已标记首次联系"}


@router.post("/care-tasks/{task_id}/complete")
@router.patch("/care-tasks/{task_id}/complete")
@router.patch("/care-tasks/{task_id}/start")
async def complete_task(
    task_id: int,
    outcome: str = "已处理",
    notes: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR, UserRole.EAP_SPECIALIST))
):
    # 如果是start操作，先标记首次联系
    import re
    from fastapi import Request as Req
    # 检查路径中是否有start
    service = CareTaskService(db)
    
    # 先尝试标记首次联系（开始处理）
    task = await service.mark_first_contact(task_id, notes)
    if not task:
        # 如果已经标记过，直接完成
        task = await service.complete_task(task_id, outcome, notes)
    elif not notes or "完成" not in (notes or ""):
        # 只是开始处理，不需要完成
        return {"success": True, "message": "已开始处理", "task_id": task_id}
    
    # 完成任务
    task = await service.complete_task(task_id, outcome, notes)
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return {"success": True, "message": "任务已完成"}


@router.patch("/care-tasks/{task_id}/escalate")
async def escalate_task(
    task_id: int,
    notes: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    from backend.models import TaskStatus
    result = await db.execute(select(CareTask).filter(CareTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task.status = TaskStatus.ESCALATED
    task.escalated_count = (task.escalated_count or 0) + 1
    task.last_escalated_at = datetime.now()
    if notes:
        task.intervention_notes = (task.intervention_notes or "") + f"\n[{datetime.now()}] 升级: {notes}"
    
    await db.commit()
    return {"success": True, "message": "任务已升级"}


@router.post("/care-tasks/check-escalation")
async def check_task_escalation(
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    service = CareTaskService(db)
    escalated = await service.check_and_escalate()
    
    return {
        "success": True,
        "message": f"检查完成，{len(escalated)}个任务被升级/催办",
        "count": len(escalated)
    }
