import json
import os
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from sqlalchemy import and_, func
from models import (
    SessionLocal, Employee, Department, StressRecord, CareTask,
    WeeklyReport, StressLevel, TaskStatus
)
from logger import log_system_event
from config import REPORT_DIR, EXPORT_DIR, HIGH_RISK_THRESHOLD


class WeeklyReportGenerator:
    def __init__(self):
        self.db = SessionLocal()
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False
    
    def close(self):
        self.db.close()
    
    def _get_week_range(self, reference_date: date = None) -> Tuple[date, date]:
        if reference_date is None:
            reference_date = date.today()
        
        week_start = reference_date - timedelta(days=reference_date.weekday())
        week_end = week_start + timedelta(days=6)
        
        return week_start, week_end
    
    def _get_previous_week_range(self, week_start: date, week_end: date) -> Tuple[date, date]:
        prev_week_end = week_start - timedelta(days=1)
        prev_week_start = prev_week_end - timedelta(days=6)
        return prev_week_start, prev_week_end
    
    def _calculate_department_stats(self, department_id: int, 
                                    week_start: date, 
                                    week_end: date) -> Dict:
        dept_employees = self.db.query(Employee.id).filter(
            and_(
                Employee.department_id == department_id,
                Employee.is_active == True
            )
        ).subquery()
        
        stress_records = self.db.query(StressRecord).filter(
            and_(
                StressRecord.employee_id.in_(dept_employees),
                StressRecord.date >= week_start,
                StressRecord.date <= week_end
            )
        ).all()
        
        if not stress_records:
            employee_count = self.db.query(Employee).filter(
                and_(
                    Employee.department_id == department_id,
                    Employee.is_active == True
                )
            ).count()
            return {
                'total_employees': employee_count,
                'avg_stress_score': 0,
                'low_count': 0,
                'medium_count': 0,
                'high_count': 0,
                'critical_count': 0,
                'high_risk_ratio': 0,
                'intervention_completion_rate': 0
            }
        
        stress_scores = [r.stress_score for r in stress_records]
        avg_score = sum(stress_scores) / len(stress_scores)
        
        low_count = sum(1 for r in stress_records if r.stress_level == StressLevel.LOW)
        medium_count = sum(1 for r in stress_records if r.stress_level == StressLevel.MEDIUM)
        high_count = sum(1 for r in stress_records if r.stress_level == StressLevel.HIGH)
        critical_count = sum(1 for r in stress_records if r.stress_level == StressLevel.CRITICAL)
        
        total_high_risk = high_count + critical_count
        high_risk_ratio = total_high_risk / len(stress_records) if stress_records else 0
        
        care_tasks = self.db.query(CareTask).filter(
            and_(
                CareTask.employee_id.in_(dept_employees),
                CareTask.created_at >= datetime.combine(week_start, datetime.min.time()),
                CareTask.created_at <= datetime.combine(week_end, datetime.max.time())
            )
        ).all()
        
        completed_tasks = sum(1 for t in care_tasks if t.status == TaskStatus.COMPLETED)
        completion_rate = completed_tasks / len(care_tasks) if care_tasks else 1.0
        
        employee_count = self.db.query(Employee).filter(
            and_(
                Employee.department_id == department_id,
                Employee.is_active == True
            )
        ).count()
        
        return {
            'total_employees': employee_count,
            'avg_stress_score': round(avg_score, 2),
            'low_count': low_count,
            'medium_count': medium_count,
            'high_count': high_count,
            'critical_count': critical_count,
            'high_risk_ratio': round(high_risk_ratio, 4),
            'intervention_completion_rate': round(completion_rate, 4),
            'total_care_tasks': len(care_tasks),
            'completed_care_tasks': completed_tasks
        }
    
    def _generate_visualizations(self, week_start: date, week_end: date,
                                  dept_data: Dict, prev_dept_data: Dict = None) -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        chart_path = os.path.join(REPORT_DIR, f'weekly_charts_{timestamp}.png')
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle(f'员工心理健康周报 ({week_start} 至 {week_end})', fontsize=16, fontweight='bold')
        
        dept_names = []
        avg_scores = []
        prev_avg_scores = []
        high_risk_ratios = []
        completion_rates = []
        
        for dept_id, stats in dept_data.items():
            dept = self.db.query(Department).filter(Department.id == dept_id).first()
            if dept:
                dept_names.append(dept.name)
                avg_scores.append(stats['avg_stress_score'])
                high_risk_ratios.append(stats['high_risk_ratio'] * 100)
                completion_rates.append(stats['intervention_completion_rate'] * 100)
                
                if prev_dept_data and dept_id in prev_dept_data:
                    prev_avg_scores.append(prev_dept_data[dept_id]['avg_stress_score'])
                else:
                    prev_avg_scores.append(None)
        
        ax1 = axes[0, 0]
        x = range(len(dept_names))
        width = 0.35
        
        bars1 = ax1.bar([i - width/2 for i in x], avg_scores, width, label='本周', color='#FF6B6B', alpha=0.8)
        if any(s is not None for s in prev_avg_scores):
            prev_scores_plot = [s if s is not None else 0 for s in prev_avg_scores]
            bars2 = ax1.bar([i + width/2 for i in x], prev_scores_plot, width, label='上周', color='#4ECDC4', alpha=0.8)
        
        ax1.set_xlabel('部门')
        ax1.set_ylabel('平均压力指数')
        ax1.set_title('各部门平均压力指数对比')
        ax1.set_xticks(x)
        ax1.set_xticklabels(dept_names, rotation=45, ha='right')
        ax1.legend()
        ax1.grid(axis='y', alpha=0.3)
        
        ax2 = axes[0, 1]
        colors = ['#95E1D3', '#FCE38A', '#F38181', '#AA96DA']
        levels = ['低压', '中压', '高压', '危急']
        counts = [
            sum(d['low_count'] for d in dept_data.values()),
            sum(d['medium_count'] for d in dept_data.values()),
            sum(d['high_count'] for d in dept_data.values()),
            sum(d['critical_count'] for d in dept_data.values())
        ]
        
        wedges, texts, autotexts = ax2.pie(counts, labels=levels, colors=colors,
                                            autopct='%1.1f%%', startangle=90)
        ax2.set_title('压力等级分布')
        
        ax3 = axes[1, 0]
        bars = ax3.bar(dept_names, high_risk_ratios, color='#FF8C42', alpha=0.8)
        ax3.axhline(y=HIGH_RISK_THRESHOLD * 100, color='red', linestyle='--', 
                    label=f'高危阈值({HIGH_RISK_THRESHOLD*100:.0f}%)')
        ax3.set_xlabel('部门')
        ax3.set_ylabel('高危占比 (%)')
        ax3.set_title('各部门高危员工占比')
        ax3.set_xticklabels(dept_names, rotation=45, ha='right')
        ax3.legend()
        ax3.grid(axis='y', alpha=0.3)
        
        ax4 = axes[1, 1]
        bars = ax4.bar(dept_names, completion_rates, color='#6C5CE7', alpha=0.8)
        ax4.set_xlabel('部门')
        ax4.set_ylabel('干预完成率 (%)')
        ax4.set_title('各部门关怀干预完成率')
        ax4.set_xticklabels(dept_names, rotation=45, ha='right')
        ax4.set_ylim(0, 105)
        ax4.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(chart_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        return chart_path
    
    def _export_to_excel(self, week_start: date, week_end: date,
                          dept_data: Dict, prev_dept_data: Dict = None) -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        excel_path = os.path.join(EXPORT_DIR, f'weekly_report_{timestamp}.xlsx')
        
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            summary_data = []
            for dept_id, stats in dept_data.items():
                dept = self.db.query(Department).filter(Department.id == dept_id).first()
                dept_name = dept.name if dept else f'部门{dept_id}'
                
                prev_stats = prev_dept_data.get(dept_id, {}) if prev_dept_data else {}
                prev_avg = prev_stats.get('avg_stress_score', 0)
                avg_change = stats['avg_stress_score'] - prev_avg
                
                summary_data.append({
                    '部门': dept_name,
                    '员工总数': stats['total_employees'],
                    '平均压力指数': stats['avg_stress_score'],
                    '较上周变化': round(avg_change, 2),
                    '低压人数': stats['low_count'],
                    '中压人数': stats['medium_count'],
                    '高压人数': stats['high_count'],
                    '危急人数': stats['critical_count'],
                    '高危占比(%)': round(stats['high_risk_ratio'] * 100, 2),
                    '干预任务数': stats.get('total_care_tasks', 0),
                    '完成任务数': stats.get('completed_care_tasks', 0),
                    '干预完成率(%)': round(stats['intervention_completion_rate'] * 100, 2)
                })
            
            df_summary = pd.DataFrame(summary_data)
            df_summary.to_excel(writer, sheet_name='部门汇总', index=False)
            
            detail_data = []
            for dept_id, stats in dept_data.items():
                dept = self.db.query(Department).filter(Department.id == dept_id).first()
                dept_name = dept.name if dept else f'部门{dept_id}'
                
                employees = self.db.query(Employee).filter(
                    and_(
                        Employee.department_id == dept_id,
                        Employee.is_active == True
                    )
                ).all()
                
                for emp in employees:
                    latest_stress = self.db.query(StressRecord).filter(
                        and_(
                            StressRecord.employee_id == emp.id,
                            StressRecord.date >= week_start,
                            StressRecord.date <= week_end
                        )
                    ).order_by(StressRecord.date.desc()).first()
                    
                    if latest_stress:
                        detail_data.append({
                            '部门': dept_name,
                            '员工工号': emp.employee_no,
                            '员工姓名': emp.name,
                            '职位': emp.position,
                            '压力指数': latest_stress.stress_score,
                            '压力等级': latest_stress.stress_level.value,
                            '统计日期': latest_stress.date
                        })
            
            if detail_data:
                df_detail = pd.DataFrame(detail_data)
                df_detail.to_excel(writer, sheet_name='员工明细', index=False)
        
        return excel_path
    
    def generate_weekly_report(self, reference_date: date = None) -> List[WeeklyReport]:
        if reference_date is None:
            reference_date = date.today()
        
        week_start, week_end = self._get_week_range(reference_date)
        prev_week_start, prev_week_end = self._get_previous_week_range(week_start, week_end)
        
        log_system_event(
            'weekly_report', 'generate',
            f'开始生成周报，日期范围：{week_start} 至 {week_end}'
        )
        
        departments = self.db.query(Department).all()
        
        dept_data = {}
        prev_dept_data = {}
        
        for dept in departments:
            dept_data[dept.id] = self._calculate_department_stats(dept.id, week_start, week_end)
            prev_dept_data[dept.id] = self._calculate_department_stats(dept.id, prev_week_start, prev_week_end)
        
        chart_path = self._generate_visualizations(week_start, week_end, dept_data, prev_dept_data)
        excel_path = self._export_to_excel(week_start, week_end, dept_data, prev_dept_data)
        
        reports = []
        
        for dept in departments:
            stats = dept_data[dept.id]
            
            report = WeeklyReport(
                week_start=week_start,
                week_end=week_end,
                department_id=dept.id,
                avg_stress_score=stats['avg_stress_score'],
                low_stress_count=stats['low_count'],
                medium_stress_count=stats['medium_count'],
                high_stress_count=stats['high_count'],
                critical_stress_count=stats['critical_count'],
                high_risk_ratio=stats['high_risk_ratio'],
                intervention_completion_rate=stats['intervention_completion_rate'],
                total_employees=stats['total_employees'],
                report_data=json.dumps(stats, ensure_ascii=False),
                excel_path=excel_path
            )
            reports.append(report)
            self.db.add(report)
        
        self.db.commit()
        
        log_system_event(
            'weekly_report', 'generate_complete',
            f'周报生成完成，共{len(reports)}份部门报告。图表：{chart_path}，Excel：{excel_path}'
        )
        
        return reports
    
    def get_weekly_trend(self, department_id: int = None, weeks: int = 8) -> Dict:
        end_date = date.today()
        start_date = end_date - timedelta(weeks=weeks)
        
        query = self.db.query(WeeklyReport).filter(
            and_(
                WeeklyReport.week_start >= start_date,
                WeeklyReport.week_end <= end_date
            )
        )
        
        if department_id:
            query = query.filter(WeeklyReport.department_id == department_id)
        
        reports = query.order_by(WeeklyReport.week_start).all()
        
        trend_data = {
            'weeks': [],
            'avg_scores': [],
            'high_risk_ratios': [],
            'completion_rates': []
        }
        
        for report in reports:
            dept = self.db.query(Department).filter(Department.id == report.department_id).first()
            dept_name = dept.name if dept else '全体'
            
            trend_data['weeks'].append(f'{report.week_start}~{report.week_end}')
            trend_data['avg_scores'].append(report.avg_stress_score)
            trend_data['high_risk_ratios'].append(report.high_risk_ratio)
            trend_data['completion_rates'].append(report.intervention_completion_rate)
        
        return trend_data
