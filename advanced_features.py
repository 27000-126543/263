import json
import os
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sqlalchemy import and_, func, or_
from models import (
    SessionLocal, Department, WeeklyReport, TeamIntervention,
    MonthlyReport, StressRecord, CareTask, CounselingAppointment,
    Employee, StressLevel, TaskStatus, AppointmentStatus, ApprovalStatus,
    SystemLog
)
from logger import log_system_event
from config import HIGH_RISK_THRESHOLD, CONSECUTIVE_WEEKS_THRESHOLD, REPORT_DIR, EXPORT_DIR


class TeamInterventionManager:
    def __init__(self):
        self.db = SessionLocal()
    
    def close(self):
        self.db.close()
    
    def _get_activity_template(self, intervention_type: str, dept_name: str) -> Dict:
        templates = {
            '减压活动': {
                '活动名称': f'{dept_name}团队减压活动',
                '活动类型': '户外拓展/冥想瑜伽/心理沙龙',
                '建议时长': '2-4小时',
                '参与人数': '全体成员',
                '预期效果': '缓解工作压力，提升团队凝聚力',
                '活动内容': [
                    '开场破冰游戏（30分钟）',
                    '压力管理专题分享（60分钟）',
                    '团队协作挑战（90分钟）',
                    '分享与总结（30分钟）'
                ],
                '所需资源': [
                    '专业心理培训师1名',
                    '活动场地',
                    '茶歇与物料',
                    '活动礼品'
                ],
                '预算预估': '5000-15000元'
            },
            '工作优化': {
                '活动名称': f'{dept_name}工作流程优化研讨',
                '活动类型': '工作坊',
                '建议时长': '3小时',
                '参与人数': '部门核心成员',
                '预期效果': '优化工作流程，减少无效加班',
                '活动内容': [
                    '现状问题梳理（45分钟）',
                    '瓶颈分析与讨论（60分钟）',
                    '优化方案制定（45分钟）',
                    '行动计划确认（30分钟）'
                ],
                '所需资源': [
                    '会议室',
                    ' facilitator 1名',
                    '白板及物料'
                ],
                '预算预估': '1000-3000元'
            },
            '团队建设': {
                '活动名称': f'{dept_name}团队凝聚力建设',
                '活动类型': '团建活动',
                '建议时长': '半天/一天',
                '参与人数': '全体成员',
                '预期效果': '增进团队沟通，改善人际关系',
                '活动内容': [
                    '团队协作游戏',
                    '共享午餐/晚餐',
                    '轻松交流环节'
                ],
                '所需资源': [
                    '团建场地',
                    '餐饮安排',
                    '活动道具'
                ],
                '预算预估': '3000-10000元'
            }
        }
        return templates.get(intervention_type, templates['减压活动'])
    
    def check_and_trigger_interventions(self) -> List[TeamIntervention]:
        log_system_event('team_intervention', 'check', '开始检查部门高危占比，触发团队干预')
        
        departments = self.db.query(Department).all()
        interventions = []
        
        for dept in departments:
            recent_reports = self.db.query(WeeklyReport).filter(
                WeeklyReport.department_id == dept.id
            ).order_by(WeeklyReport.week_start.desc()).limit(CONSECUTIVE_WEEKS_THRESHOLD).all()
            
            if len(recent_reports) < CONSECUTIVE_WEEKS_THRESHOLD:
                continue
            
            all_above_threshold = all(
                report.high_risk_ratio >= HIGH_RISK_THRESHOLD 
                for report in recent_reports
            )
            
            if not all_above_threshold:
                continue
            
            existing = self.db.query(TeamIntervention).filter(
                and_(
                    TeamIntervention.department_id == dept.id,
                    TeamIntervention.triggered_date >= date.today() - timedelta(days=7),
                    TeamIntervention.status.in_([ApprovalStatus.PENDING, ApprovalStatus.APPROVED])
                )
            ).first()
            
            if existing:
                continue
            
            avg_ratio = sum(r.high_risk_ratio for r in recent_reports) / len(recent_reports)
            
            if avg_ratio >= 0.4:
                intervention_type = '减压活动'
            elif avg_ratio >= 0.3:
                intervention_type = '工作优化'
            else:
                intervention_type = '团队建设'
            
            activity_plan = self._get_activity_template(intervention_type, dept.name)
            
            intervention = TeamIntervention(
                department_id=dept.id,
                triggered_date=date.today(),
                high_risk_ratio=round(avg_ratio, 4),
                consecutive_weeks=len(recent_reports),
                intervention_type=intervention_type,
                activity_plan=json.dumps(activity_plan, ensure_ascii=False, indent=2),
                status=ApprovalStatus.PENDING
            )
            
            interventions.append(intervention)
            self.db.add(intervention)
            
            log_system_event(
                'team_intervention', 'trigger',
                f'部门 {dept.name} 连续{len(recent_reports)}周高危占比超阈值，'
                f'平均占比{round(avg_ratio*100, 2)}%，触发{intervention_type}建议',
                related_id=intervention.id,
                related_type='TeamIntervention'
            )
        
        if interventions:
            self.db.commit()
        
        log_system_event(
            'team_intervention', 'check_complete',
            f'检查完成，共触发{len(interventions)}个团队干预建议'
        )
        
        return interventions
    
    def approve_intervention(self, intervention_id: int, approver_id: int,
                             comments: str = None) -> Optional[TeamIntervention]:
        intervention = self.db.query(TeamIntervention).filter(
            TeamIntervention.id == intervention_id
        ).first()
        
        if not intervention:
            return None
        
        intervention.status = ApprovalStatus.APPROVED
        intervention.approver_id = approver_id
        intervention.approved_at = datetime.now()
        intervention.approval_comments = comments
        
        self.db.commit()
        self.db.refresh(intervention)
        
        log_system_event(
            'team_intervention', 'approve',
            f'团队干预建议ID {intervention_id} 已审批通过',
            related_id=intervention.id,
            related_type='TeamIntervention'
        )
        
        return intervention
    
    def reject_intervention(self, intervention_id: int, approver_id: int,
                            comments: str) -> Optional[TeamIntervention]:
        intervention = self.db.query(TeamIntervention).filter(
            TeamIntervention.id == intervention_id
        ).first()
        
        if not intervention:
            return None
        
        intervention.status = ApprovalStatus.REJECTED
        intervention.approver_id = approver_id
        intervention.approved_at = datetime.now()
        intervention.approval_comments = comments
        
        self.db.commit()
        self.db.refresh(intervention)
        
        log_system_event(
            'team_intervention', 'reject',
            f'团队干预建议ID {intervention_id} 已被拒绝，原因：{comments}',
            related_id=intervention.id,
            related_type='TeamIntervention'
        )
        
        return intervention


class MonthlyReportGenerator:
    def __init__(self):
        self.db = SessionLocal()
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False
    
    def close(self):
        self.db.close()
    
    def generate_monthly_report(self, year: int = None, month: int = None) -> MonthlyReport:
        if year is None or month is None:
            today = date.today()
            if today.month == 1:
                year = today.year - 1
                month = 12
            else:
                year = today.year
                month = today.month - 1
        
        log_system_event('monthly_report', 'generate', f'开始生成{year}年{month}月月度报告')
        
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        stress_records = self.db.query(StressRecord).filter(
            and_(
                StressRecord.date >= start_date,
                StressRecord.date <= end_date
            )
        ).all()
        
        avg_stress = 0
        if stress_records:
            avg_stress = sum(r.stress_score for r in stress_records) / len(stress_records)
        
        counseling_sessions = self.db.query(CounselingAppointment).filter(
            and_(
                CounselingAppointment.status == AppointmentStatus.COMPLETED,
                CounselingAppointment.appointment_time >= datetime.combine(start_date, datetime.min.time()),
                CounselingAppointment.appointment_time <= datetime.combine(end_date, datetime.max.time())
            )
        ).all()
        
        stress_downgrade_count = 0
        total_with_post_score = 0
        for session in counseling_sessions:
            if session.post_stress_score is not None and session.employee_id:
                pre_stress = self.db.query(StressRecord).filter(
                    and_(
                        StressRecord.employee_id == session.employee_id,
                        StressRecord.date <= session.appointment_time.date(),
                        StressRecord.date >= session.appointment_time.date() - timedelta(days=7)
                    )
                ).order_by(StressRecord.date.desc()).first()
                
                if pre_stress and session.post_stress_score < pre_stress.stress_score:
                    stress_downgrade_count += 1
                    total_with_post_score += 1
                elif pre_stress:
                    total_with_post_score += 1
        
        stress_downgrade_rate = stress_downgrade_count / total_with_post_score if total_with_post_score > 0 else 0
        
        satisfaction_scores = [s.satisfaction_score for s in counseling_sessions if s.satisfaction_score]
        avg_satisfaction = sum(satisfaction_scores) / len(satisfaction_scores) if satisfaction_scores else 0
        
        total_interventions = self.db.query(CareTask).filter(
            and_(
                CareTask.created_at >= datetime.combine(start_date, datetime.min.time()),
                CareTask.created_at <= datetime.combine(end_date, datetime.max.time())
            )
        ).count()
        
        start_prev_month = date(year, month - 1, 1) if month > 1 else date(year - 1, 12, 1)
        end_prev_month = start_date - timedelta(days=1)
        
        active_start = self.db.query(Employee).filter(Employee.is_active == True).count()
        
        report_data = {
            'avg_stress_score': round(avg_stress, 2),
            'stress_downgrade_rate': round(stress_downgrade_rate, 4),
            'avg_satisfaction_score': round(avg_satisfaction, 2),
            'total_interventions': total_interventions,
            'total_counseling_sessions': len(counseling_sessions),
            'total_employees': active_start,
            'stress_level_distribution': {
                'low': sum(1 for r in stress_records if r.stress_level == StressLevel.LOW),
                'medium': sum(1 for r in stress_records if r.stress_level == StressLevel.MEDIUM),
                'high': sum(1 for r in stress_records if r.stress_level == StressLevel.HIGH),
                'critical': sum(1 for r in stress_records if r.stress_level == StressLevel.CRITICAL)
            }
        }
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        pdf_path = os.path.join(REPORT_DIR, f'monthly_report_{year}_{month}_{timestamp}.pdf')
        
        self._generate_monthly_charts(year, month, report_data)
        
        report = MonthlyReport(
            year=year,
            month=month,
            avg_stress_score=round(avg_stress, 2),
            stress_downgrade_rate=round(stress_downgrade_rate, 4),
            avg_satisfaction_score=round(avg_satisfaction, 2),
            turnover_rate=0,
            total_interventions=total_interventions,
            total_counseling_sessions=len(counseling_sessions),
            report_data=json.dumps(report_data, ensure_ascii=False),
            pdf_path=pdf_path
        )
        
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        
        log_system_event(
            'monthly_report', 'generate_complete',
            f'{year}年{month}月月度报告生成完成，'
            f'平均压力指数：{round(avg_stress, 2)}，'
            f'压力降级率：{round(stress_downgrade_rate*100, 2)}%，'
            f'平均满意度：{round(avg_satisfaction, 2)}'
        )
        
        return report
    
    def _generate_monthly_charts(self, year: int, month: int, report_data: Dict):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        chart_path = os.path.join(REPORT_DIR, f'monthly_charts_{year}_{month}_{timestamp}.png')
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle(f'{year}年{month}月 员工心理健康干预效果分析', fontsize=16, fontweight='bold')
        
        ax1 = axes[0, 0]
        levels = ['低压', '中压', '高压', '危急']
        colors = ['#95E1D3', '#FCE38A', '#F38181', '#AA96DA']
        counts = [
            report_data['stress_level_distribution']['low'],
            report_data['stress_level_distribution']['medium'],
            report_data['stress_level_distribution']['high'],
            report_data['stress_level_distribution']['critical']
        ]
        ax1.bar(levels, counts, color=colors, alpha=0.8)
        ax1.set_title('压力等级分布')
        ax1.set_ylabel('人数')
        ax1.grid(axis='y', alpha=0.3)
        
        ax2 = axes[0, 1]
        metrics = ['咨询后压力降级率', '平均满意度']
        values = [report_data['stress_downgrade_rate'] * 100, report_data['avg_satisfaction_score'] * 20]
        colors2 = ['#4ECDC4', '#FF6B6B']
        bars = ax2.bar(metrics, values, color=colors2, alpha=0.8)
        ax2.set_title('干预效果指标')
        ax2.set_ylabel('百分比 / 评分')
        ax2.set_ylim(0, 105)
        for bar, val in zip(bars, values):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                     f'{val:.1f}%', ha='center')
        ax2.grid(axis='y', alpha=0.3)
        
        ax3 = axes[1, 0]
        labels = ['关怀干预任务', '心理咨询会话']
        values3 = [report_data['total_interventions'], report_data['total_counseling_sessions']]
        if sum(values3) > 0:
            ax3.pie(values3, labels=labels, autopct='%1.1f%%', colors=['#6C5CE7', '#A29BFE'])
        else:
            ax3.text(0.5, 0.5, '本月暂无服务数据', ha='center', va='center', fontsize=12)
            ax3.axis('off')
        ax3.set_title('服务总量分布')
        
        ax4 = axes[1, 1]
        kpis = ['平均压力指数', '高危占比(估算)']
        kpi_values = [report_data['avg_stress_score'], 
                     (report_data['stress_level_distribution']['high'] + 
                      report_data['stress_level_distribution']['critical']) / 
                     max(1, sum(report_data['stress_level_distribution'].values())) * 100]
        colors4 = ['#FD79A8', '#FDCB6E']
        bars4 = ax4.bar(kpis, kpi_values, color=colors4, alpha=0.8)
        ax4.set_title('关键健康指标')
        ax4.set_ylabel('数值')
        ax4.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(chart_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        return chart_path


class QueryExporter:
    def __init__(self):
        self.db = SessionLocal()
    
    def close(self):
        self.db.close()
    
    def query_intervention_records(self, employee_no: str = None, department_id: int = None,
                                   start_date: date = None, end_date: date = None,
                                   stress_level: StressLevel = None,
                                   batch_size: int = 1000) -> List[Dict]:
        log_system_event('query_export', 'query', f'查询干预记录，条件：工号={employee_no}, 部门={department_id}, '
                                                   f'时间={start_date}~{end_date}, 等级={stress_level}')
        
        query = self.db.query(
            CareTask, Employee, StressRecord, Department
        ).join(
            Employee, CareTask.employee_id == Employee.id
        ).outerjoin(
            StressRecord, CareTask.stress_record_id == StressRecord.id
        ).outerjoin(
            Department, Employee.department_id == Department.id
        )
        
        if employee_no:
            query = query.filter(Employee.employee_no.like(f'%{employee_no}%'))
        
        if department_id:
            query = query.filter(Employee.department_id == department_id)
        
        if start_date:
            query = query.filter(CareTask.created_at >= datetime.combine(start_date, datetime.min.time()))
        
        if end_date:
            query = query.filter(CareTask.created_at <= datetime.combine(end_date, datetime.max.time()))
        
        if stress_level:
            query = query.filter(StressRecord.stress_level == stress_level)
        
        records = query.limit(batch_size).all()
        
        result = []
        for care_task, employee, stress_record, department in records:
            result.append({
                '任务ID': care_task.id,
                '员工工号': employee.employee_no,
                '员工姓名': employee.name,
                '部门': department.name if department else '',
                '职位': employee.position,
                '压力指数': stress_record.stress_score if stress_record else '',
                '压力等级': stress_record.stress_level.value if stress_record else '',
                '任务标题': care_task.task_title,
                '状态': care_task.status.value,
                '优先级': care_task.priority,
                '分配时间': care_task.assigned_at.strftime('%Y-%m-%d %H:%M:%S') if care_task.assigned_at else '',
                '首次联系': '是' if care_task.is_first_contact_made else '否',
                '完成时间': care_task.completed_at.strftime('%Y-%m-%d %H:%M:%S') if care_task.completed_at else '',
                '结果': care_task.outcome or ''
            })
        
        return result
    
    def query_stress_history(self, employee_id: int = None, department_id: int = None,
                             start_date: date = None, end_date: date = None) -> List[Dict]:
        query = self.db.query(
            StressRecord, Employee, Department
        ).join(
            Employee, StressRecord.employee_id == Employee.id
        ).outerjoin(
            Department, Employee.department_id == Department.id
        )
        
        if employee_id:
            query = query.filter(Employee.id == employee_id)
        
        if department_id:
            query = query.filter(Employee.department_id == department_id)
        
        if start_date:
            query = query.filter(StressRecord.date >= start_date)
        
        if end_date:
            query = query.filter(StressRecord.date <= end_date)
        
        records = query.order_by(StressRecord.date.desc()).limit(5000).all()
        
        result = []
        for stress_record, employee, department in records:
            result.append({
                '日期': stress_record.date.isoformat(),
                '员工工号': employee.employee_no,
                '员工姓名': employee.name,
                '部门': department.name if department else '',
                '压力指数': stress_record.stress_score,
                '压力等级': stress_record.stress_level.value,
                '考勤因素': stress_record.attendance_factor,
                '绩效因素': stress_record.performance_factor,
                '请假因素': stress_record.leave_factor,
                '工单因素': stress_record.ticket_factor,
                '趋势因素': stress_record.historical_trend_factor
            })
        
        return result
    
    def export_to_excel(self, data: List[Dict], filename_prefix: str = 'export') -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        excel_path = os.path.join(EXPORT_DIR, f'{filename_prefix}_{timestamp}.xlsx')
        
        if data:
            df = pd.DataFrame(data)
            df.to_excel(excel_path, index=False, engine='openpyxl')
            
            log_system_event(
                'query_export', 'export',
                f'数据导出完成，共{len(data)}条记录，文件：{excel_path}'
            )
        else:
            df = pd.DataFrame({'提示': ['无数据可导出']})
            df.to_excel(excel_path, index=False, engine='openpyxl')
        
        return excel_path
    
    def get_system_logs(self, module: str = None, start_date: date = None,
                        end_date: date = None, level: str = None,
                        limit: int = 500) -> List[Dict]:
        query = self.db.query(SystemLog)
        
        if module:
            query = query.filter(SystemLog.module == module)
        
        if start_date:
            query = query.filter(SystemLog.timestamp >= datetime.combine(start_date, datetime.min.time()))
        
        if end_date:
            query = query.filter(SystemLog.timestamp <= datetime.combine(end_date, datetime.max.time()))
        
        if level:
            query = query.filter(SystemLog.level == level)
        
        logs = query.order_by(SystemLog.timestamp.desc()).limit(limit).all()
        
        result = []
        for log in logs:
            result.append({
                '时间': log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                '模块': log.module,
                '操作': log.action,
                '级别': log.level,
                '消息': log.message,
                '员工ID': log.employee_id or '',
                '关联ID': log.related_id or '',
                '关联类型': log.related_type or ''
            })
        
        return result
