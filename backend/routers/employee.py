import os
import shutil
from datetime import datetime, date, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, func, desc, or_
import pandas as pd

from backend.models import get_async_db, Employee, Department, UserRole
from backend.auth import get_current_user, require_role
from backend.schemas import (
    EmployeeResponse, EmployeeCreate, EmployeeUpdate, EmployeeDetailResponse,
    DepartmentResponse, DepartmentCreate, PaginatedResponse
)
from backend.services import DataGenerator, StressCalculator
from backend.services import DataGenerator as data_gen_service

router = APIRouter(prefix="/api", tags=["员工与部门"])


@router.get("/departments", response_model=List[DepartmentResponse])
async def get_departments(
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    result = await db.execute(select(Department).order_by(Department.name))
    departments = result.scalars().all()
    return departments


@router.post("/departments", response_model=DepartmentResponse)
async def create_department(
    dept: DepartmentCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    existing = await db.execute(
        select(Department).filter(Department.name == dept.name)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="部门名称已存在")
    
    new_dept = Department(**dept.model_dump())
    db.add(new_dept)
    await db.commit()
    await db.refresh(new_dept)
    return new_dept


@router.get("/employees", response_model=PaginatedResponse)
async def get_employees(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = None,
    department_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    query = select(Employee, Department).outerjoin(
        Department, Employee.department_id == Department.id
    )
    
    if keyword:
        query = query.filter(
            or_(
                Employee.name.like(f"%{keyword}%"),
                Employee.employee_no.like(f"%{keyword}%")
            )
        )
    
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    
    if is_active is not None:
        query = query.filter(Employee.is_active == is_active)
    
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    query = query.order_by(Employee.id).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    rows = result.all()
    
    employee_responses = []
    for emp, dept in rows:
        emp_dict = EmployeeResponse.model_validate(emp).model_dump()
        emp_dict['department_name'] = dept.name if dept else ''
        employee_responses.append(emp_dict)
    
    return PaginatedResponse(
        items=employee_responses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@router.get("/employees/{employee_id}", response_model=EmployeeDetailResponse)
async def get_employee_detail(
    employee_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(get_current_user)
):
    result = await db.execute(
        select(Employee, Department).outerjoin(
            Department, Employee.department_id == Department.id
        ).filter(Employee.id == employee_id)
    )
    row = result.first()
    
    if not row:
        raise HTTPException(status_code=404, detail="员工不存在")
    
    employee, dept = row
    emp_dict = EmployeeResponse.model_validate(employee).model_dump()
    emp_dict['department_name'] = dept.name if dept else ''
    
    from backend.models import StressRecord, CareTask, TaskStatus
    stress_result = await db.execute(
        select(StressRecord).filter(StressRecord.employee_id == employee_id)
        .order_by(desc(StressRecord.date)).limit(1)
    )
    latest_stress = stress_result.scalar_one_or_none()
    
    if latest_stress:
        emp_dict['latest_stress_score'] = latest_stress.stress_score
        emp_dict['latest_stress_level'] = latest_stress.stress_level
    
    active_tasks = await db.execute(
        select(func.count(CareTask.id)).filter(
            and_(
                CareTask.employee_id == employee_id,
                CareTask.status.in_([TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.ESCALATED])
            )
        )
    )
    emp_dict['active_tasks_count'] = active_tasks.scalar() or 0
    
    return emp_dict


@router.post("/employees", response_model=EmployeeResponse)
async def create_employee(
    emp: EmployeeCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    existing = await db.execute(
        select(Employee).filter(Employee.employee_no == emp.employee_no)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="员工工号已存在")
    
    new_emp = Employee(**emp.model_dump())
    db.add(new_emp)
    await db.commit()
    await db.refresh(new_emp)
    
    emp_dict = EmployeeResponse.model_validate(new_emp).model_dump()
    
    # 获取部门名称
    dept_result = await db.execute(
        select(Department).filter(Department.id == new_emp.department_id)
    )
    dept = dept_result.scalar_one_or_none()
    emp_dict['department_name'] = dept.name if dept else ''
    
    return emp_dict


@router.put("/employees/{employee_id}", response_model=EmployeeResponse)
async def update_employee(
    employee_id: int,
    emp_update: EmployeeUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    result = await db.execute(
        select(Employee).filter(Employee.id == employee_id)
    )
    employee = result.scalar_one_or_none()
    
    if not employee:
        raise HTTPException(status_code=404, detail="员工不存在")
    
    update_data = emp_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(employee, key, value)
    
    await db.commit()
    await db.refresh(employee)
    
    emp_dict = EmployeeResponse.model_validate(employee).model_dump()
    
    # 获取部门名称
    dept_result = await db.execute(
        select(Department).filter(Department.id == employee.department_id)
    )
    dept = dept_result.scalar_one_or_none()
    emp_dict['department_name'] = dept.name if dept else ''
    
    return emp_dict


@router.post("/data/generate-sample")
async def generate_sample_data(
    num_employees: int = Query(100, ge=10, le=1000),
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN))
):
    generator = DataGenerator(db)
    result = await generator.generate_sample_data(num_employees)
    
    return {
        "success": True,
        "message": f"成功生成{num_employees}名员工的模拟数据",
        "data": result
    }


@router.post("/data/import-csv")
async def import_csv_data(
    file: UploadFile = File(...),
    data_type: str = Query("employees", enum=["employees", "attendance", "performance"]),
    db: AsyncSession = Depends(get_async_db),
    current_user = Depends(require_role(UserRole.ADMIN, UserRole.HR))
):
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="请上传CSV文件")
    
    file_location = f"uploads/{datetime.now().timestamp()}_{file.filename}"
    os.makedirs("uploads", exist_ok=True)
    
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        df = pd.read_csv(file_location)
        imported = 0
        failed = 0
        errors = []
        
        if data_type == "employees":
            for _, row in df.iterrows():
                try:
                    emp = Employee(
                        employee_no=str(row.get('工号', row.get('employee_no', ''))),
                        name=str(row.get('姓名', row.get('name', ''))),
                        gender=str(row.get('性别', row.get('gender', ''))),
                        age=int(row.get('年龄', row.get('age', 0)) or 0),
                        position=str(row.get('职位', row.get('position', ''))),
                        email=str(row.get('邮箱', row.get('email', ''))),
                        phone=str(row.get('电话', row.get('phone', ''))),
                        is_active=bool(row.get('在职', row.get('is_active', True)))
                    )
                    db.add(emp)
                    imported += 1
                except Exception as e:
                    failed += 1
                    errors.append(f"第{_+2}行: {str(e)}")
            
            await db.commit()
        
        elif data_type == "attendance":
            from backend.models import Attendance
            for _, row in df.iterrows():
                try:
                    emp_result = await db.execute(
                        select(Employee.id).filter(Employee.employee_no == str(row.get('工号', '')))
                    )
                    emp_id = emp_result.scalar()
                    if not emp_id:
                        failed += 1
                        errors.append(f"第{_+2}行: 员工不存在")
                        continue
                    
                    att = Attendance(
                        employee_id=emp_id,
                        date=datetime.strptime(str(row.get('日期', '')), '%Y-%m-%d').date() if row.get('日期') else date.today(),
                        work_hours=float(row.get('工时', 0) or 0),
                        is_late=bool(row.get('迟到', False)),
                        is_early_leave=bool(row.get('早退', False)),
                        is_absent=bool(row.get('缺勤', False)),
                        overtime_hours=float(row.get('加班时长', 0) or 0)
                    )
                    db.add(att)
                    imported += 1
                except Exception as e:
                    failed += 1
                    errors.append(f"第{_+2}行: {str(e)}")
            
            await db.commit()
        
        elif data_type == "performance":
            from backend.models import Performance
            for _, row in df.iterrows():
                try:
                    emp_result = await db.execute(
                        select(Employee.id).filter(Employee.employee_no == str(row.get('工号', '')))
                    )
                    emp_id = emp_result.scalar()
                    if not emp_id:
                        failed += 1
                        errors.append(f"第{_+2}行: 员工不存在")
                        continue
                    
                    perf = Performance(
                        employee_id=emp_id,
                        period=str(row.get('周期', row.get('period', ''))),
                        score=float(row.get('评分', row.get('score', 0)) or 0),
                        kpi_completion_rate=float(row.get('KPI完成率', 0) or 0),
                        task_completion_rate=float(row.get('任务完成率', 0) or 0)
                    )
                    db.add(perf)
                    imported += 1
                except Exception as e:
                    failed += 1
                    errors.append(f"第{_+2}行: {str(e)}")
            
            await db.commit()
        
        os.remove(file_location)
        
        return {
            "success": True,
            "message": f"导入完成，成功{imported}条，失败{failed}条",
            "imported_count": imported,
            "failed_count": failed,
            "errors": errors[:10]
        }
        
    except Exception as e:
        if os.path.exists(file_location):
            os.remove(file_location)
        raise HTTPException(status_code=500, detail=f"文件处理失败: {str(e)}")
