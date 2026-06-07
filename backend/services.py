import json
import random
import uuid
import os
from datetime import datetime, date, timedelta
from typing import List, Dict, Tuple, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, func, or_, desc
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from backend.config import settings
from backend.models import (
    Employee, Department, StressRecord, CareTask, Counselor,
    CounselingAppointment, WeeklyReport, MonthlyReport, TeamIntervention,
    StressLevel, TaskStatus, AppointmentStatus, ApprovalStatus,
    Attendance, Performance, LeaveRecord, Ticket, EAPSpecialist, SystemLog
)


class StressCalculator:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def _get_attendance_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        days_back = 30
        start_date = target_date - timedelta(days=days_back)
        
        result = await self.db.execute(
            select(Attendance).filter(
                and_(
                    Attendance.employee_id == employee_id,
                    Attendance.date >= start_date,
                    Attendance.date <= target_date
                )
            )
        )
        attendances = result.scalars().all()
        
        if not attendances:
            return 0.0, {'reason': '无考勤数据'}
        
        total_days = len(attendances)
        late_count = sum(1 for a in attendances if a.is_late)
        early_leave_count = sum(1 for a in attendances if a.is_early_leave)
        absent_count = sum(1 for a in attendances if a.is_absent)
        total_overtime = sum(a.overtime_hours or 0 for a in attendances)
        avg_work_hours = sum(a.work_hours or 0 for a in attendances) / total_days if total_days > 0 else 0
        
        late_rate = late_count / total_days if total_days > 0 else 0
        early_leave_rate = early_leave_count / total_days if total_days > 0 else 0
        absent_rate = absent_count / total_days if total_days > 0 else 0
        avg_overtime = total_overtime / total_days if total_days > 0 else 0
        
        score = 0.0
        score += min(late_rate * 100, 30)
        score += min(early_leave_rate * 100, 20)
        score += min(absent_rate * 150, 40)
        score += min(avg_overtime * 8, 35)
        
        if avg_work_hours > 10:
            score += min((avg_work_hours - 10) * 10, 25)
        elif avg_work_hours < 6:
            score += min((6 - avg_work_hours) * 8, 20)
        
        score = min(score, 100)
        
        return score, {
            'late_count': late_count,
            'early_leave_count': early_leave_count,
            'absent_count': absent_count,
            'total_overtime_hours': round(total_overtime, 2),
            'avg_overtime_hours': round(avg_overtime, 2),
            'avg_work_hours': round(avg_work_hours, 2),
            'attendance_days': total_days
        }
    
    async def _get_performance_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        result = await self.db.execute(
            select(Performance).filter(
                Performance.employee_id == employee_id
            ).order_by(desc(Performance.created_at)).limit(3)
        )
        performances = result.scalars().all()
        
        if not performances:
            return 0.0, {'reason': '无绩效数据'}
        
        latest_score = performances[0].score or 0
        avg_score = sum(p.score or 0 for p in performances) / len(performances)
        
        score_decline = 0
        if len(performances) >= 2:
            score_decline = max(0, (performances[-1].score or 0) - latest_score)
        
        score = 0.0
        
        if latest_score < 60:
            score += 40
        elif latest_score < 70:
            score += 25
        elif latest_score < 80:
            score += 15
        
        if score_decline > 15:
            score += 35
        elif score_decline > 10:
            score += 20
        elif score_decline > 5:
            score += 10
        
        if performances[0].task_completion_rate and performances[0].task_completion_rate < 0.7:
            score += 20
        
        if performances[0].kpi_completion_rate and performances[0].kpi_completion_rate < 0.7:
            score += 20
        
        score = min(score, 100)
        
        return score, {
            'latest_score': round(latest_score, 2),
            'avg_score': round(avg_score, 2),
            'score_decline': round(score_decline, 2),
            'task_completion_rate': round(performances[0].task_completion_rate or 0, 2),
            'kpi_completion_rate': round(performances[0].kpi_completion_rate or 0, 2)
        }
    
    async def _get_leave_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        days_back = 90
        start_date = target_date - timedelta(days=days_back)
        
        result = await self.db.execute(
            select(LeaveRecord).filter(
                and_(
                    LeaveRecord.employee_id == employee_id,
                    LeaveRecord.start_date >= start_date,
                    LeaveRecord.start_date <= target_date
                )
            )
        )
        leaves = result.scalars().all()
        
        if not leaves:
            return 0.0, {'leave_count': 0, 'total_days': 0}
        
        total_leave_days = sum(l.days or 0 for l in leaves)
        sick_leave_days = sum(l.days or 0 for l in leaves if l.leave_type == '病假')
        frequent_leaves = 0
        
        leave_dates = sorted([l.start_date for l in leaves])
        for i in range(len(leave_dates) - 1):
            if (leave_dates[i+1] - leave_dates[i]).days <= 7:
                frequent_leaves += 1
        
        score = 0.0
        score += min(total_leave_days * 3, 40)
        score += min(sick_leave_days * 5, 35)
        score += min(frequent_leaves * 15, 40)
        score = min(score, 100)
        
        return score, {
            'leave_count': len(leaves),
            'total_leave_days': round(total_leave_days, 2),
            'sick_leave_days': round(sick_leave_days, 2),
            'frequent_leave_count': frequent_leaves
        }
    
    async def _get_ticket_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        days_back = 30
        start_date = target_date - timedelta(days=days_back)
        
        result = await self.db.execute(
            select(Ticket).filter(
                and_(
                    Ticket.employee_id == employee_id,
                    Ticket.created_date >= start_date,
                    Ticket.created_date <= target_date
                )
            )
        )
        tickets = result.scalars().all()
        
        if not tickets:
            return 0.0, {'ticket_count': 0}
        
        ticket_count = len(tickets)
        high_priority_count = sum(1 for t in tickets if t.priority in ['高', '紧急'])
        unresolved_count = sum(1 for t in tickets if t.status != '已解决')
        avg_sentiment = sum(t.sentiment_score or 0 for t in tickets) / ticket_count
        
        resolved_tickets = [t for t in tickets if t.resolution_hours]
        avg_resolution_hours = sum(t.resolution_hours for t in resolved_tickets) / len(resolved_tickets) if resolved_tickets else 0
        
        score = 0.0
        score += min(ticket_count * 5, 30)
        score += min(high_priority_count * 10, 30)
        score += min(unresolved_count * 8, 25)
        
        if avg_sentiment < -0.2:
            score += min(abs(avg_sentiment) * 80, 35)
        
        if avg_resolution_hours > 48:
            score += 20
        elif avg_resolution_hours > 24:
            score += 10
        
        score = min(score, 100)
        
        return score, {
            'ticket_count': ticket_count,
            'high_priority_count': high_priority_count,
            'unresolved_count': unresolved_count,
            'avg_sentiment': round(avg_sentiment, 2),
            'avg_resolution_hours': round(avg_resolution_hours, 2)
        }
    
    async def _get_trend_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        days_back = 60
        start_date = target_date - timedelta(days=days_back)
        
        result = await self.db.execute(
            select(StressRecord).filter(
                and_(
                    StressRecord.employee_id == employee_id,
                    StressRecord.date >= start_date,
                    StressRecord.date <= target_date
                )
            ).order_by(StressRecord.date)
        )
        history = result.scalars().all()
        
        if len(history) < 5:
            return 0.0, {'reason': '历史数据不足'}
        
        recent_scores = [r.stress_score for r in history[-7:]]
        earlier_scores = [r.stress_score for r in history[-14:-7]] if len(history) >= 14 else recent_scores[:7]
        
        recent_avg = sum(recent_scores) / len(recent_scores) if recent_scores else 0
        earlier_avg = sum(earlier_scores) / len(earlier_scores) if earlier_scores else 0
        
        upward_trend = recent_avg - earlier_avg
        
        trend_score = 0.0
        if upward_trend > 15:
            trend_score += 35
        elif upward_trend > 10:
            trend_score += 25
        elif upward_trend > 5:
            trend_score += 15
        
        high_streak = 0
        for r in reversed(history[-14:]):
            if r.stress_score >= 60:
                high_streak += 1
            else:
                break
        
        trend_score += min(high_streak * 3, 25)
        trend_score = min(trend_score, 100)
        
        return trend_score, {
            'recent_avg': round(recent_avg, 2),
            'earlier_avg': round(earlier_avg, 2),
            'upward_trend': round(upward_trend, 2),
            'high_streak_days': high_streak,
            'history_days': len(history)
        }
    
    def _determine_level(self, score: float) -> StressLevel:
        if score >= settings.STRESS_LEVELS['critical']['min']:
            return StressLevel.CRITICAL
        elif score >= settings.STRESS_LEVELS['high']['min']:
            return StressLevel.HIGH
        elif score >= settings.STRESS_LEVELS['medium']['min']:
            return StressLevel.MEDIUM
        else:
            return StressLevel.LOW
    
    async def calculate_for_employee(self, employee_id: int, target_date: date = None) -> StressRecord:
        if target_date is None:
            target_date = date.today()
        
        existing = await self.db.execute(
            select(StressRecord).filter(
                and_(
                    StressRecord.employee_id == employee_id,
                    StressRecord.date == target_date
                )
            )
        )
        record = existing.scalar_one_or_none()
        if record:
            return record
        
        att_score, att_detail = await self._get_attendance_factor(employee_id, target_date)
        perf_score, perf_detail = await self._get_performance_factor(employee_id, target_date)
        leave_score, leave_detail = await self._get_leave_factor(employee_id, target_date)
        ticket_score, ticket_detail = await self._get_ticket_factor(employee_id, target_date)
        trend_score, trend_detail = await self._get_trend_factor(employee_id, target_date)
        
        weights = {
            'attendance': 0.20,
            'performance': 0.25,
            'leave': 0.15,
            'ticket': 0.15,
            'trend': 0.25
        }
        
        total_score = (
            att_score * weights['attendance'] +
            perf_score * weights['performance'] +
            leave_score * weights['leave'] +
            ticket_score * weights['ticket'] +
            trend_score * weights['trend']
        )
        total_score = max(0, min(100, total_score))
        
        stress_level = self._determine_level(total_score)
        
        factors_detail = json.dumps({
            'attendance': {'score': round(att_score, 2), 'detail': att_detail},
            'performance': {'score': round(perf_score, 2), 'detail': perf_detail},
            'leave': {'score': round(leave_score, 2), 'detail': leave_detail},
            'ticket': {'score': round(ticket_score, 2), 'detail': ticket_detail},
            'trend': {'score': round(trend_score, 2), 'detail': trend_detail}
        }, ensure_ascii=False)
        
        record = StressRecord(
            employee_id=employee_id,
            date=target_date,
            stress_score=round(total_score, 2),
            stress_level=stress_level,
            attendance_factor=round(att_score, 2),
            performance_factor=round(perf_score, 2),
            leave_factor=round(leave_score, 2),
            ticket_factor=round(ticket_score, 2),
            historical_trend_factor=round(trend_score, 2),
            factors_detail=factors_detail
        )
        
        self.db.add(record)
        await self.db.flush()
        
        await self._log_system_event('stress_engine', 'calculate', 
                                     f'员工ID {employee_id} 压力指数: {round(total_score, 2)} - {stress_level.value}',
                                     employee_id=employee_id, related_id=record.id, related_type='StressRecord')
        
        return record
    
    async def calculate_all(self, target_date: date = None) -> List[StressRecord]:
        if target_date is None:
            target_date = date.today()
        
        result = await self.db.execute(
            select(Employee).filter(Employee.is_active == True)
        )
        employees = result.scalars().all()
        
        records = []
        for emp in employees:
            try:
                record = await self.calculate_for_employee(emp.id, target_date)
                records.append(record)
            except Exception as e:
                await self._log_system_event('stress_engine', 'calculate_error',
                                             f'员工ID {emp.id} 计算失败: {str(e)}',
                                             level='error', employee_id=emp.id)
        
        await self.db.commit()
        return records
    
    async def _log_system_event(self, module: str, action: str, message: str, level: str = 'info',
                                employee_id: int = None, user_id: int = None,
                                related_id: int = None, related_type: str = None):
        log = SystemLog(
            module=module,
            action=action,
            level=level,
            message=message,
            employee_id=employee_id,
            user_id=user_id,
            related_id=related_id,
            related_type=related_type
        )
        self.db.add(log)


class CareTaskService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_task_for_stress(self, stress_record: StressRecord) -> Optional[CareTask]:
        if stress_record.stress_level not in [StressLevel.HIGH, StressLevel.CRITICAL]:
            return None
        
        existing = await self.db.execute(
            select(CareTask).filter(
                and_(
                    CareTask.employee_id == stress_record.employee_id,
                    CareTask.stress_record_id == stress_record.id,
                    CareTask.status.in_([TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.ESCALATED])
                )
            )
        )
        if existing.scalar_one_or_none():
            return existing.scalar_one_or_none()
        
        result = await self.db.execute(
            select(EAPSpecialist).filter(EAPSpecialist.is_active == True)
            .order_by(EAPSpecialist.current_caseload.asc())
        )
        specialists = result.scalars().all()
        if not specialists:
            return None
        
        specialist = specialists[0]
        is_critical = stress_record.stress_level == StressLevel.CRITICAL
        
        emp_result = await self.db.execute(
            select(Employee).filter(Employee.id == stress_record.employee_id)
        )
        employee = emp_result.scalar_one_or_none()
        
        task = CareTask(
            employee_id=stress_record.employee_id,
            specialist_id=specialist.id,
            stress_record_id=stress_record.id,
            task_title=f'员工{employee.name if employee else ""}心理健康关怀 - {("危急" if is_critical else "高压")}',
            description=f'压力指数达到{stress_record.stress_score}分，等级为{("危急" if is_critical else "高压")}',
            status=TaskStatus.PENDING,
            priority='critical' if is_critical else 'high',
            first_contact_deadline=datetime.now() + timedelta(hours=settings.FIRST_CONTACT_HOURS),
            is_first_contact_made=False,
            escalated_count=0
        )
        
        self.db.add(task)
        specialist.current_caseload = (specialist.current_caseload or 0) + 1
        
        await self.db.flush()
        return task
    
    async def create_tasks_for_high_risk(self, target_date: date = None) -> List[CareTask]:
        if target_date is None:
            target_date = date.today()
        
        result = await self.db.execute(
            select(StressRecord).filter(
                and_(
                    StressRecord.date == target_date,
                    StressRecord.stress_level.in_([StressLevel.HIGH, StressLevel.CRITICAL])
                )
            )
        )
        high_risk = result.scalars().all()
        
        tasks = []
        for sr in high_risk:
            task = await self.create_task_for_stress(sr)
            if task:
                tasks.append(task)
        
        await self.db.commit()
        return tasks
    
    async def check_and_escalate(self) -> List[CareTask]:
        now = datetime.now()
        
        result = await self.db.execute(
            select(CareTask).filter(
                CareTask.status.in_([TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.ESCALATED])
            )
        )
        tasks = result.scalars().all()
        
        escalated = []
        for task in tasks:
            if not task.is_first_contact_made and task.first_contact_deadline < now:
                if task.status != TaskStatus.ESCALATED:
                    task.status = TaskStatus.ESCALATED
                    task.escalated_count = (task.escalated_count or 0) + 1
                    task.last_escalated_at = now
                    escalated.append(task)
            elif task.status == TaskStatus.ESCALATED and task.last_escalated_at:
                next_reminder = task.last_escalated_at + timedelta(hours=settings.ESCALATION_INTERVAL_HOURS)
                if next_reminder < now and not task.is_first_contact_made:
                    task.escalated_count = (task.escalated_count or 0) + 1
                    task.last_escalated_at = now
                    escalated.append(task)
        
        if escalated:
            await self.db.commit()
        
        return escalated
    
    async def mark_first_contact(self, task_id: int, notes: str = '') -> Optional[CareTask]:
        result = await self.db.execute(
            select(CareTask).filter(CareTask.id == task_id)
        )
        task = result.scalar_one_or_none()
        if not task:
            return None
        
        task.is_first_contact_made = True
        task.first_contact_time = datetime.now()
        task.status = TaskStatus.IN_PROGRESS
        
        if notes:
            task.intervention_notes = (task.intervention_notes or '') + f'\n[{datetime.now()}] 首次联系: {notes}'
        
        await self.db.commit()
        return task
    
    async def complete_task(self, task_id: int, outcome: str, notes: str = '') -> Optional[CareTask]:
        result = await self.db.execute(
            select(CareTask).filter(CareTask.id == task_id)
        )
        task = result.scalar_one_or_none()
        if not task:
            return None
        
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.now()
        task.outcome = outcome
        
        if notes:
            task.intervention_notes = (task.intervention_notes or '') + f'\n[{datetime.now()}] 结案: {notes}'
        
        if task.specialist_id:
            spec_result = await self.db.execute(
                select(EAPSpecialist).filter(EAPSpecialist.id == task.specialist_id)
            )
            specialist = spec_result.scalar_one_or_none()
            if specialist:
                specialist.current_caseload = max(0, (specialist.current_caseload or 0) - 1)
        
        await self.db.commit()
        return task


class CounselingService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    def _parse_specs(self, specs_str: str) -> List[str]:
        if not specs_str:
            return []
        return [s.strip() for s in specs_str.split(',') if s.strip()]
    
    async def match_counselors(self, concern_type: str = None, top_n: int = 5) -> List[Tuple[Counselor, float, Dict]]:
        result = await self.db.execute(
            select(Counselor).filter(Counselor.is_active == True)
        )
        counselors = result.scalars().all()
        
        scored = []
        for c in counselors:
            score = 0.0
            details = {}
            
            c_specs = self._parse_specs(c.specializations)
            if concern_type and concern_type in c_specs:
                score += 40
                details['specialization_match'] = True
            else:
                details['specialization_match'] = False
            
            score += min((c.years_of_experience or 0) * 1.5, 20)
            details['experience_score'] = min((c.years_of_experience or 0) * 1.5, 20)
            
            score += (c.rating or 5.0) * 4
            details['rating_score'] = (c.rating or 5.0) * 4
            
            now = datetime.now()
            week_later = now + timedelta(days=7)
            appt_result = await self.db.execute(
                select(func.count(CounselingAppointment.id)).filter(
                    and_(
                        CounselingAppointment.counselor_id == c.id,
                        CounselingAppointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                        CounselingAppointment.appointment_time >= now,
                        CounselingAppointment.appointment_time <= week_later
                    )
                )
            )
            weekly_count = appt_result.scalar() or 0
            avail_score = max(0, 30 - weekly_count * 5)
            score += avail_score
            details['availability_score'] = avail_score
            details['weekly_appointments'] = weekly_count
            
            score = min(score, 100)
            details['total_score'] = round(score, 2)
            
            scored.append((c, score, details))
        
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_n]
    
    async def create_appointment(self, concern_type: str = None, concern_description: str = None,
                                 appointment_time: datetime = None, employee_id: int = None,
                                 is_anonymous: bool = True, counselor_id: int = None) -> CounselingAppointment:
        anonymous_token = uuid.uuid4().hex if is_anonymous else None
        emp_id = None if is_anonymous else employee_id
        
        if counselor_id:
            c_result = await self.db.execute(
                select(Counselor).filter(and_(Counselor.id == counselor_id, Counselor.is_active == True))
            )
            counselor = c_result.scalar_one_or_none()
            if not counselor:
                raise ValueError('咨询师不存在')
            match_score = 80.0
        else:
            matches = await self.match_counselors(concern_type, top_n=1)
            if not matches:
                raise ValueError('无可用咨询师')
            counselor, match_score, _ = matches[0]
        
        if appointment_time:
            appt_time = appointment_time
        else:
            now = datetime.now()
            appt_time = now + timedelta(days=1)
            appt_time = appt_time.replace(hour=14, minute=0, second=0, microsecond=0)
        
        appt = CounselingAppointment(
            employee_id=emp_id,
            counselor_id=counselor.id,
            anonymous_token=anonymous_token,
            appointment_time=appt_time,
            duration_minutes=60,
            concern_type=concern_type,
            concern_description=concern_description,
            status=AppointmentStatus.PENDING,
            match_score=round(match_score, 2),
            reminder_sent=False
        )
        
        self.db.add(appt)
        await self.db.commit()
        await self.db.refresh(appt)
        
        return appt
    
    async def confirm_appointment(self, appt_id: int) -> Optional[CounselingAppointment]:
        result = await self.db.execute(
            select(CounselingAppointment).filter(CounselingAppointment.id == appt_id)
        )
        appt = result.scalar_one_or_none()
        if not appt:
            return None
        
        appt.status = AppointmentStatus.CONFIRMED
        await self.db.commit()
        return appt
    
    async def complete_appointment(self, appt_id: int, satisfaction_score: int = None,
                                   feedback: str = None, post_stress_score: float = None) -> Optional[CounselingAppointment]:
        result = await self.db.execute(
            select(CounselingAppointment).filter(CounselingAppointment.id == appt_id)
        )
        appt = result.scalar_one_or_none()
        if not appt:
            return None
        
        appt.status = AppointmentStatus.COMPLETED
        appt.satisfaction_score = satisfaction_score
        appt.feedback = feedback
        appt.post_stress_score = post_stress_score
        
        await self.db.commit()
        return appt


class DataGenerator:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def generate_sample_data(self, num_employees: int = 100) -> Dict:
        dept_names = ['技术部', '产品部', '市场部', '人力资源部', '财务部', '运营部', '客服部']
        departments = []
        for name in dept_names:
            d = Department(name=name)
            self.db.add(d)
            departments.append(d)
        await self.db.flush()
        
        employees = []
        for i in range(num_employees):
            emp = Employee(
                employee_no=f'EMP{str(i+1).zfill(5)}',
                name=f'员工{i+1}',
                gender=random.choice(['男', '女']),
                age=random.randint(22, 55),
                department_id=random.choice(departments).id,
                position=random.choice(['工程师', '经理', '主管', '专员', '分析师', '设计师']),
                hire_date=date.today() - timedelta(days=random.randint(30, 3650)),
                phone=f'138{random.randint(10000000, 99999999)}',
                email=f'employee{i+1}@company.com',
                is_active=True
            )
            employees.append(emp)
            self.db.add(emp)
        await self.db.flush()
        
        for i in range(10):
            spec = EAPSpecialist(
                name=f'EAP专员{i+1}',
                employee_no=f'EAP{str(i+1).zfill(3)}',
                phone=f'139{random.randint(10000000, 99999999)}',
                email=f'eap{i+1}@company.com',
                specializations=','.join(random.sample([
                    '焦虑障碍', '抑郁障碍', '职场压力', '人际关系',
                    '睡眠问题', '家庭婚姻', '职业倦怠', '危机干预'
                ], random.randint(2, 4))),
                is_active=True,
                current_caseload=0
            )
            self.db.add(spec)
        
        for i in range(8):
            c = Counselor(
                name=f'咨询师{i+1}',
                license_no=f'LIC{str(i+1).zfill(6)}',
                specializations=','.join(random.sample([
                    '焦虑障碍', '抑郁障碍', '职场压力', '人际关系',
                    '睡眠问题', '家庭婚姻', '职业倦怠', '危机干预'
                ], random.randint(3, 5))),
                years_of_experience=random.randint(3, 20),
                rating=round(random.uniform(3.5, 5.0), 1),
                availability='周一至周五 9:00-18:00',
                is_active=True
            )
            self.db.add(c)
        
        await self.db.commit()
        
        today = date.today()
        for day_offset in range(14):
            target_date = today - timedelta(days=day_offset)
            await self._generate_daily_data(employees, target_date)
        
        await self._generate_performance_data(employees)
        await self._generate_leave_data(employees, today, 90)
        await self._generate_ticket_data(employees, today, 90)
        
        calculator = StressCalculator(self.db)
        for day_offset in range(14):
            target_date = today - timedelta(days=day_offset)
            for emp in employees:
                try:
                    await calculator.calculate_for_employee(emp.id, target_date)
                except:
                    pass
        
        await self.db.commit()
        
        return {
            'employees': num_employees,
            'departments': len(departments),
            'eap_specialists': 10,
            'counselors': 8,
            'history_days': 14
        }
    
    async def _generate_daily_data(self, employees: List[Employee], target_date: date):
        for emp in employees:
            is_absent = random.random() < 0.03
            is_late = random.random() < 0.15 if not is_absent else False
            is_early = random.random() < 0.1 if not is_absent else False
            overtime = random.uniform(0, 4) if random.random() < 0.3 else 0
            
            check_in = None
            check_out = None
            work_hours = 0
            
            if not is_absent:
                base_hour = 9 if not is_late else random.randint(9, 11)
                check_in = datetime.combine(target_date, datetime.min.time()).replace(
                    hour=base_hour, minute=random.randint(0, 59)
                )
                end_hour = 18 if not is_early else random.randint(15, 17)
                check_out = datetime.combine(target_date, datetime.min.time()).replace(
                    hour=end_hour + int(overtime), minute=random.randint(0, 59)
                )
                work_hours = (check_out - check_in).total_seconds() / 3600
            
            att = Attendance(
                employee_id=emp.id,
                date=target_date,
                check_in=check_in,
                check_out=check_out,
                work_hours=work_hours,
                is_late=is_late,
                is_early_leave=is_early,
                is_absent=is_absent,
                overtime_hours=overtime,
                source='模拟数据'
            )
            self.db.add(att)
    
    async def _generate_performance_data(self, employees: List[Employee]):
        today = date.today()
        period = f'{today.year}-{today.month}'
        for emp in employees:
            p = Performance(
                employee_id=emp.id,
                period=period,
                score=random.uniform(60, 95),
                kpi_completion_rate=random.uniform(0.5, 1.2),
                project_count=random.randint(0, 8),
                task_completion_rate=random.uniform(0.6, 1.0),
                quality_score=random.uniform(60, 100),
                peer_rating=random.uniform(3, 5),
                source='模拟数据'
            )
            self.db.add(p)
    
    async def _generate_leave_data(self, employees: List[Employee], today: date, days_back: int):
        leave_types = ['年假', '病假', '事假', '婚假', '产假', '调休']
        start_date = today - timedelta(days=days_back)
        
        for emp in employees:
            if random.random() < 0.4:
                for _ in range(random.randint(1, 3)):
                    leave_days = random.choice([0.5, 1, 2, 3, 5])
                    ls = start_date + timedelta(days=random.randint(0, days_back - int(leave_days)))
                    le = ls + timedelta(days=int(leave_days - 0.5) if leave_days % 1 == 0.5 else int(leave_days - 1))
                    
                    leave = LeaveRecord(
                        employee_id=emp.id,
                        leave_type=random.choice(leave_types),
                        start_date=ls,
                        end_date=le,
                        days=leave_days,
                        reason='系统模拟',
                        status='已批准',
                        source='模拟数据'
                    )
                    self.db.add(leave)
    
    async def _generate_ticket_data(self, employees: List[Employee], today: date, days_back: int):
        titles = ['系统登录问题', '网络连接故障', '申请权限开通', '设备报修',
                  '软件安装请求', '数据查询异常', '流程审批问题', '账户解锁申请']
        start_date = today - timedelta(days=days_back)
        
        for emp in employees:
            if random.random() < 0.5:
                for _ in range(random.randint(1, 5)):
                    created = start_date + timedelta(days=random.randint(0, days_back))
                    resolved = created + timedelta(days=random.randint(0, 5)) if random.random() < 0.8 else None
                    res_hours = None
                    if resolved:
                        res_hours = (datetime.combine(resolved, datetime.min.time()) - 
                                    datetime.combine(created, datetime.min.time())).total_seconds() / 3600
                    
                    t = Ticket(
                        employee_id=emp.id,
                        ticket_no=f'TKT{uuid.uuid4().hex[:8].upper()}',
                        title=random.choice(titles),
                        description='模拟工单',
                        priority=random.choice(['低', '中', '高', '紧急']),
                        status='已解决' if resolved else '处理中',
                        created_date=created,
                        resolved_date=resolved,
                        resolution_hours=res_hours,
                        sentiment_score=random.uniform(-0.5, 0.8),
                        source='模拟数据'
                    )
                    self.db.add(t)
