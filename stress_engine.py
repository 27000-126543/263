import json
from datetime import date, timedelta, datetime
from typing import Dict, List, Tuple
from sqlalchemy import and_
from models import (
    SessionLocal, Employee, StressRecord, Attendance, Performance,
    LeaveRecord, Ticket, StressLevel
)
from logger import log_system_event
from config import STRESS_LEVELS


class StressEngine:
    def __init__(self):
        self.db = SessionLocal()
    
    def close(self):
        self.db.close()
    
    def _calculate_attendance_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        days_back = 30
        start_date = target_date - timedelta(days=days_back)
        
        attendances = self.db.query(Attendance).filter(
            and_(
                Attendance.employee_id == employee_id,
                Attendance.date >= start_date,
                Attendance.date <= target_date
            )
        ).all()
        
        if not attendances:
            return 0.0, {'reason': '无考勤数据'}
        
        total_days = len(attendances)
        late_count = sum(1 for a in attendances if a.is_late)
        early_leave_count = sum(1 for a in attendances if a.is_early_leave)
        absent_count = sum(1 for a in attendances if a.is_absent)
        total_overtime = sum(a.overtime_hours for a in attendances)
        avg_work_hours = sum(a.work_hours for a in attendances) / total_days if total_days > 0 else 0
        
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
        
        details = {
            'late_count': late_count,
            'early_leave_count': early_leave_count,
            'absent_count': absent_count,
            'total_overtime_hours': round(total_overtime, 2),
            'avg_overtime_hours': round(avg_overtime, 2),
            'avg_work_hours': round(avg_work_hours, 2),
            'attendance_days': total_days
        }
        
        return score, details
    
    def _calculate_performance_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        performances = self.db.query(Performance).filter(
            Performance.employee_id == employee_id
        ).order_by(Performance.created_at.desc()).limit(3).all()
        
        if not performances:
            return 0.0, {'reason': '无绩效数据'}
        
        latest_score = performances[0].score
        avg_score = sum(p.score for p in performances) / len(performances)
        
        score_decline = 0
        if len(performances) >= 2:
            score_decline = max(0, performances[-1].score - latest_score)
        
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
        
        details = {
            'latest_score': round(latest_score, 2),
            'avg_score': round(avg_score, 2),
            'score_decline': round(score_decline, 2),
            'task_completion_rate': round(performances[0].task_completion_rate or 0, 2),
            'kpi_completion_rate': round(performances[0].kpi_completion_rate or 0, 2)
        }
        
        return score, details
    
    def _calculate_leave_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        days_back = 90
        start_date = target_date - timedelta(days=days_back)
        
        leaves = self.db.query(LeaveRecord).filter(
            and_(
                LeaveRecord.employee_id == employee_id,
                LeaveRecord.start_date >= start_date,
                LeaveRecord.start_date <= target_date
            )
        ).all()
        
        if not leaves:
            return 0.0, {'leave_count': 0, 'total_days': 0}
        
        total_leave_days = sum(l.days for l in leaves)
        sick_leave_days = sum(l.days for l in leaves if l.leave_type == '病假')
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
        
        details = {
            'leave_count': len(leaves),
            'total_leave_days': round(total_leave_days, 2),
            'sick_leave_days': round(sick_leave_days, 2),
            'frequent_leave_count': frequent_leaves
        }
        
        return score, details
    
    def _calculate_ticket_factor(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        days_back = 30
        start_date = target_date - timedelta(days=days_back)
        
        tickets = self.db.query(Ticket).filter(
            and_(
                Ticket.employee_id == employee_id,
                Ticket.created_date >= start_date,
                Ticket.created_date <= target_date
            )
        ).all()
        
        if not tickets:
            return 0.0, {'ticket_count': 0}
        
        ticket_count = len(tickets)
        high_priority_count = sum(1 for t in tickets if t.priority in ['高', '紧急'])
        unresolved_count = sum(1 for t in tickets if t.status != '已解决')
        avg_sentiment = sum(t.sentiment_score or 0 for t in tickets) / ticket_count
        avg_resolution_hours = 0
        resolved_tickets = [t for t in tickets if t.resolution_hours]
        if resolved_tickets:
            avg_resolution_hours = sum(t.resolution_hours for t in resolved_tickets) / len(resolved_tickets)
        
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
        
        details = {
            'ticket_count': ticket_count,
            'high_priority_count': high_priority_count,
            'unresolved_count': unresolved_count,
            'avg_sentiment': round(avg_sentiment, 2),
            'avg_resolution_hours': round(avg_resolution_hours, 2)
        }
        
        return score, details
    
    def _calculate_historical_trend(self, employee_id: int, target_date: date) -> Tuple[float, Dict]:
        days_back = 60
        start_date = target_date - timedelta(days=days_back)
        
        history = self.db.query(StressRecord).filter(
            and_(
                StressRecord.employee_id == employee_id,
                StressRecord.date >= start_date,
                StressRecord.date <= target_date
            )
        ).order_by(StressRecord.date).all()
        
        if len(history) < 5:
            return 0.0, {'reason': '历史数据不足'}
        
        recent_scores = [r.stress_score for r in history[-7:]]
        earlier_scores = [r.stress_score for r in history[-14:-7]] if len(history) >= 14 else recent_scores[:7]
        
        recent_avg = sum(recent_scores) / len(recent_scores) if recent_scores else 0
        earlier_avg = sum(earlier_scores) / len(earlier_scores) if earlier_scores else 0
        
        trend_score = 0.0
        upward_trend = recent_avg - earlier_avg
        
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
        
        details = {
            'recent_avg': round(recent_avg, 2),
            'earlier_avg': round(earlier_avg, 2),
            'upward_trend': round(upward_trend, 2),
            'high_streak_days': high_streak,
            'history_days': len(history)
        }
        
        return trend_score, details
    
    def calculate_stress_score(self, employee_id: int, target_date: date = None) -> StressRecord:
        if target_date is None:
            target_date = date.today()
        
        existing = self.db.query(StressRecord).filter(
            and_(
                StressRecord.employee_id == employee_id,
                StressRecord.date == target_date
            )
        ).first()
        
        if existing:
            return existing
        
        attendance_score, attendance_detail = self._calculate_attendance_factor(employee_id, target_date)
        performance_score, performance_detail = self._calculate_performance_factor(employee_id, target_date)
        leave_score, leave_detail = self._calculate_leave_factor(employee_id, target_date)
        ticket_score, ticket_detail = self._calculate_ticket_factor(employee_id, target_date)
        trend_score, trend_detail = self._calculate_historical_trend(employee_id, target_date)
        
        weights = {
            'attendance': 0.20,
            'performance': 0.25,
            'leave': 0.15,
            'ticket': 0.15,
            'trend': 0.25
        }
        
        total_score = (
            attendance_score * weights['attendance'] +
            performance_score * weights['performance'] +
            leave_score * weights['leave'] +
            ticket_score * weights['ticket'] +
            trend_score * weights['trend']
        )
        
        total_score = max(0, min(100, total_score))
        
        stress_level = self._determine_stress_level(total_score)
        
        factors_detail = json.dumps({
            'attendance': {'score': round(attendance_score, 2), 'detail': attendance_detail},
            'performance': {'score': round(performance_score, 2), 'detail': performance_detail},
            'leave': {'score': round(leave_score, 2), 'detail': leave_detail},
            'ticket': {'score': round(ticket_score, 2), 'detail': ticket_detail},
            'trend': {'score': round(trend_score, 2), 'detail': trend_detail}
        }, ensure_ascii=False)
        
        record = StressRecord(
            employee_id=employee_id,
            date=target_date,
            stress_score=round(total_score, 2),
            stress_level=stress_level,
            attendance_factor=round(attendance_score, 2),
            performance_factor=round(performance_score, 2),
            leave_factor=round(leave_score, 2),
            ticket_factor=round(ticket_score, 2),
            historical_trend_factor=round(trend_score, 2),
            factors_detail=factors_detail
        )
        
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        
        log_system_event(
            'stress_engine', 'calculate',
            f'员工ID {employee_id} 压力指数计算完成: {round(total_score, 2)} - {stress_level.value}',
            employee_id=employee_id,
            related_id=record.id,
            related_type='StressRecord'
        )
        
        return record
    
    def _determine_stress_level(self, score: float) -> StressLevel:
        if score >= STRESS_LEVELS['critical']['min']:
            return StressLevel.CRITICAL
        elif score >= STRESS_LEVELS['high']['min']:
            return StressLevel.HIGH
        elif score >= STRESS_LEVELS['medium']['min']:
            return StressLevel.MEDIUM
        else:
            return StressLevel.LOW
    
    def calculate_all_employees(self, target_date: date = None) -> List[StressRecord]:
        if target_date is None:
            target_date = date.today()
        
        log_system_event('stress_engine', 'calculate_all', f'开始批量计算员工压力指数，日期：{target_date}')
        
        employees = self.db.query(Employee).filter(Employee.is_active == True).all()
        records = []
        
        for emp in employees:
            try:
                record = self.calculate_stress_score(emp.id, target_date)
                records.append(record)
            except Exception as e:
                log_system_event(
                    'stress_engine', 'calculate_error',
                    f'员工ID {emp.id} 压力指数计算失败: {str(e)}',
                    level='error',
                    employee_id=emp.id
                )
        
        level_counts = {}
        for r in records:
            level = r.stress_level.value
            level_counts[level] = level_counts.get(level, 0) + 1
        
        log_system_event(
            'stress_engine', 'calculate_all_complete',
            f'批量计算完成，共{len(records)}名员工。分级统计: {level_counts}'
        )
        
        return records
    
    def get_high_risk_employees(self, target_date: date = None) -> List[StressRecord]:
        if target_date is None:
            target_date = date.today()
        
        return self.db.query(StressRecord).filter(
            and_(
                StressRecord.date == target_date,
                StressRecord.stress_level.in_([StressLevel.HIGH, StressLevel.CRITICAL])
            )
        ).all()
