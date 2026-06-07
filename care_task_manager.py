from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy import and_
from models import (
    SessionLocal, Employee, StressRecord, CareTask, EAPSpecialist,
    TaskStatus, StressLevel
)
from logger import log_system_event
from config import FIRST_CONTACT_HOURS, ESCALATION_INTERVAL_HOURS


class CareTaskManager:
    def __init__(self):
        self.db = SessionLocal()
    
    def close(self):
        self.db.close()
    
    def _find_best_specialist(self, employee: Employee, stress_record: StressRecord) -> Optional[EAPSpecialist]:
        specialists = self.db.query(EAPSpecialist).filter(
            EAPSpecialist.is_active == True
        ).order_by(EAPSpecialist.current_caseload.asc()).all()
        
        if not specialists:
            return None
        
        return specialists[0]
    
    def create_care_task(self, stress_record: StressRecord) -> Optional[CareTask]:
        if stress_record.stress_level not in [StressLevel.HIGH, StressLevel.CRITICAL]:
            return None
        
        existing_task = self.db.query(CareTask).filter(
            and_(
                CareTask.employee_id == stress_record.employee_id,
                CareTask.stress_record_id == stress_record.id,
                CareTask.status.in_([TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.ESCALATED])
            )
        ).first()
        
        if existing_task:
            return existing_task
        
        employee = self.db.query(Employee).filter(Employee.id == stress_record.employee_id).first()
        if not employee:
            return None
        
        specialist = self._find_best_specialist(employee, stress_record)
        if not specialist:
            log_system_event(
                'care_task', 'no_specialist',
                f'员工ID {employee.id} 无法分配EAP专员，无可用专员',
                level='warning',
                employee_id=employee.id
            )
            return None
        
        is_critical = stress_record.stress_level == StressLevel.CRITICAL
        priority = 'critical' if is_critical else 'high'
        
        task = CareTask(
            employee_id=employee.id,
            specialist_id=specialist.id,
            stress_record_id=stress_record.id,
            task_title=f'员工{employee.name}心理健康关怀 - {("危急" if is_critical else "高压")}',
            description=f'员工{employee.name}（工号：{employee.employee_no}）压力指数达到{stress_record.stress_score}分，'
                       f'等级为{("危急" if is_critical else "高压")}，请立即开展关怀干预。',
            status=TaskStatus.PENDING,
            priority=priority,
            first_contact_deadline=datetime.now() + timedelta(hours=FIRST_CONTACT_HOURS),
            is_first_contact_made=False,
            escalated_count=0
        )
        
        self.db.add(task)
        
        specialist.current_caseload += 1
        
        self.db.commit()
        self.db.refresh(task)
        
        log_system_event(
            'care_task', 'create',
            f'为员工ID {employee.id} 创建关怀任务ID {task.id}，分配给EAP专员ID {specialist.id}',
            employee_id=employee.id,
            related_id=task.id,
            related_type='CareTask'
        )
        
        return task
    
    def create_tasks_for_high_risk(self, target_date=None) -> List[CareTask]:
        if target_date is None:
            target_date = datetime.now().date()
        
        log_system_event('care_task', 'batch_create', f'开始为高危员工批量创建关怀任务')
        
        high_risk_records = self.db.query(StressRecord).filter(
            and_(
                StressRecord.date == target_date,
                StressRecord.stress_level.in_([StressLevel.HIGH, StressLevel.CRITICAL])
            )
        ).all()
        
        tasks = []
        for record in high_risk_records:
            task = self.create_care_task(record)
            if task:
                tasks.append(task)
        
        log_system_event(
            'care_task', 'batch_create_complete',
            f'批量创建关怀任务完成，共创建{len(tasks)}个任务'
        )
        
        return tasks
    
    def check_and_escalate_tasks(self) -> List[CareTask]:
        now = datetime.now()
        log_system_event('care_task', 'check_escalation', '开始检查超时任务并升级')
        
        pending_tasks = self.db.query(CareTask).filter(
            CareTask.status.in_([TaskStatus.PENDING, TaskStatus.IN_PROGRESS])
        ).all()
        
        escalated_tasks = []
        
        for task in pending_tasks:
            if not task.is_first_contact_made and task.first_contact_deadline < now:
                task.status = TaskStatus.ESCALATED
                task.escalated_count = (task.escalated_count or 0) + 1
                task.last_escalated_at = now
                
                escalated_tasks.append(task)
                
                log_system_event(
                    'care_task', 'escalate',
                    f'关怀任务ID {task.id} 首次联系超时，已升级至HR总监。升级次数：{task.escalated_count}',
                    level='warning',
                    employee_id=task.employee_id,
                    related_id=task.id,
                    related_type='CareTask'
                )
            
            elif task.status == TaskStatus.ESCALATED and task.last_escalated_at:
                next_reminder = task.last_escalated_at + timedelta(hours=ESCALATION_INTERVAL_HOURS)
                if next_reminder < now and not task.is_first_contact_made:
                    task.escalated_count = (task.escalated_count or 0) + 1
                    task.last_escalated_at = now
                    
                    escalated_tasks.append(task)
                    
                    log_system_event(
                        'care_task', 'reminder',
                        f'关怀任务ID {task.id} 升级催办提醒。升级次数：{task.escalated_count}',
                        level='warning',
                        employee_id=task.employee_id,
                        related_id=task.id,
                        related_type='CareTask'
                    )
        
        if escalated_tasks:
            self.db.commit()
        
        log_system_event(
            'care_task', 'check_escalation_complete',
            f'检查完成，共{len(escalated_tasks)}个任务被升级/催办'
        )
        
        return escalated_tasks
    
    def mark_first_contact(self, task_id: int, notes: str = '') -> Optional[CareTask]:
        task = self.db.query(CareTask).filter(CareTask.id == task_id).first()
        if not task:
            return None
        
        task.is_first_contact_made = True
        task.first_contact_time = datetime.now()
        task.status = TaskStatus.IN_PROGRESS
        
        if notes:
            task.intervention_notes = (task.intervention_notes or '') + f'\n[{datetime.now()}] 首次联系: {notes}'
        
        self.db.commit()
        self.db.refresh(task)
        
        log_system_event(
            'care_task', 'first_contact',
            f'关怀任务ID {task_id} 已完成首次联系',
            employee_id=task.employee_id,
            related_id=task.id,
            related_type='CareTask'
        )
        
        return task
    
    def complete_task(self, task_id: int, outcome: str, notes: str = '') -> Optional[CareTask]:
        task = self.db.query(CareTask).filter(CareTask.id == task_id).first()
        if not task:
            return None
        
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.now()
        task.outcome = outcome
        
        if notes:
            task.intervention_notes = (task.intervention_notes or '') + f'\n[{datetime.now()}] 结案: {notes}'
        
        if task.specialist:
            task.specialist.current_caseload = max(0, task.specialist.current_caseload - 1)
        
        self.db.commit()
        self.db.refresh(task)
        
        log_system_event(
            'care_task', 'complete',
            f'关怀任务ID {task_id} 已完成，结果：{outcome}',
            employee_id=task.employee_id,
            related_id=task.id,
            related_type='CareTask'
        )
        
        return task
    
    def get_pending_tasks(self, specialist_id: int = None) -> List[CareTask]:
        query = self.db.query(CareTask).filter(
            CareTask.status.in_([TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.ESCALATED])
        )
        
        if specialist_id:
            query = query.filter(CareTask.specialist_id == specialist_id)
        
        return query.order_by(CareTask.priority.desc(), CareTask.assigned_at.asc()).all()
