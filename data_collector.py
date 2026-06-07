import random
from datetime import date, timedelta, datetime
from typing import List, Dict
from models import (
    SessionLocal, Employee, Department, Attendance, Performance, 
    LeaveRecord, Ticket, EAPSpecialist, Counselor
)
from logger import log_system_event
import uuid


class DataCollector:
    def __init__(self):
        self.db = SessionLocal()
    
    def close(self):
        self.db.close()
    
    def initialize_sample_data(self, num_employees: int = 100):
        log_system_event('data_collector', 'init_sample', '开始初始化示例数据')
        
        departments = ['技术部', '产品部', '市场部', '人力资源部', '财务部', '运营部', '客服部']
        dept_objs = []
        for dept_name in departments:
            dept = Department(name=dept_name)
            self.db.add(dept)
            dept_objs.append(dept)
        self.db.commit()
        
        for i in range(num_employees):
            employee = Employee(
                employee_no=f'EMP{str(i+1).zfill(5)}',
                name=f'员工{i+1}',
                gender=random.choice(['男', '女']),
                age=random.randint(22, 55),
                department_id=random.choice(dept_objs).id,
                position=random.choice(['工程师', '经理', '主管', '专员', '分析师', '设计师']),
                hire_date=date.today() - timedelta(days=random.randint(30, 3650)),
                phone=f'138{random.randint(10000000, 99999999)}',
                email=f'employee{i+1}@company.com',
                is_active=True
            )
            self.db.add(employee)
        self.db.commit()
        
        for i in range(10):
            specialist = EAPSpecialist(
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
            self.db.add(specialist)
        
        for i in range(8):
            counselor = Counselor(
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
            self.db.add(counselor)
        
        self.db.commit()
        log_system_event('data_collector', 'init_sample', f'完成初始化：{num_employees}名员工、{len(departments)}个部门、10名EAP专员、8名咨询师')
    
    def collect_attendance(self, collect_date: date = None) -> List[Attendance]:
        if collect_date is None:
            collect_date = date.today()
        
        log_system_event('data_collector', 'collect_attendance', f'开始采集{collect_date}的考勤数据')
        
        employees = self.db.query(Employee).filter(Employee.is_active == True).all()
        attendances = []
        
        for emp in employees:
            is_absent = random.random() < 0.03
            is_late = random.random() < 0.15 if not is_absent else False
            is_early_leave = random.random() < 0.1 if not is_absent else False
            overtime = random.uniform(0, 4) if random.random() < 0.3 else 0
            
            check_in = None
            check_out = None
            work_hours = 0
            
            if not is_absent:
                base_hour = 9 if not is_late else random.randint(9, 11)
                base_minute = random.randint(0, 59)
                check_in = datetime.combine(collect_date, datetime.min.time()).replace(
                    hour=base_hour, minute=base_minute
                )
                
                end_hour = 18 if not is_early_leave else random.randint(15, 17)
                end_minute = random.randint(0, 59)
                check_out = datetime.combine(collect_date, datetime.min.time()).replace(
                    hour=end_hour + int(overtime), minute=end_minute
                )
                
                work_hours = (check_out - check_in).total_seconds() / 3600
            
            attendance = Attendance(
                employee_id=emp.id,
                date=collect_date,
                check_in=check_in,
                check_out=check_out,
                work_hours=work_hours,
                is_late=is_late,
                is_early_leave=is_early_leave,
                is_absent=is_absent,
                overtime_hours=overtime,
                source='考勤系统'
            )
            attendances.append(attendance)
            self.db.add(attendance)
        
        self.db.commit()
        log_system_event('data_collector', 'collect_attendance', f'完成采集{collect_date}的考勤数据，共{len(attendances)}条')
        return attendances
    
    def collect_performance(self, period: str = None) -> List[Performance]:
        if period is None:
            today = date.today()
            period = f'{today.year}-{today.month}'
        
        log_system_event('data_collector', 'collect_performance', f'开始采集{period}的绩效数据')
        
        employees = self.db.query(Employee).filter(Employee.is_active == True).all()
        performances = []
        
        for emp in employees:
            base_score = random.uniform(60, 95)
            variance = random.uniform(-15, 10)
            score = max(0, min(100, base_score + variance))
            
            performance = Performance(
                employee_id=emp.id,
                period=period,
                score=score,
                kpi_completion_rate=random.uniform(0.5, 1.2),
                project_count=random.randint(0, 8),
                task_completion_rate=random.uniform(0.6, 1.0),
                quality_score=random.uniform(60, 100),
                peer_rating=random.uniform(3, 5),
                comments='系统自动生成',
                source='绩效系统'
            )
            performances.append(performance)
            self.db.add(performance)
        
        self.db.commit()
        log_system_event('data_collector', 'collect_performance', f'完成采集{period}的绩效数据，共{len(performances)}条')
        return performances
    
    def collect_leave_records(self, start_date: date = None, days: int = 30) -> List[LeaveRecord]:
        if start_date is None:
            start_date = date.today() - timedelta(days=days)
        
        log_system_event('data_collector', 'collect_leave', f'开始采集最近{days}天的请假数据')
        
        employees = self.db.query(Employee).filter(Employee.is_active == True).all()
        leave_types = ['年假', '病假', '事假', '婚假', '产假', '调休']
        leave_records = []
        
        for emp in employees:
            if random.random() < 0.3:
                num_leaves = random.randint(1, 3)
                for _ in range(num_leaves):
                    leave_days = random.choice([0.5, 1, 2, 3, 5])
                    leave_start = start_date + timedelta(days=random.randint(0, days - int(leave_days)))
                    leave_end = leave_start + timedelta(days=int(leave_days - 0.5) if leave_days % 1 == 0.5 else int(leave_days - 1))
                    
                    leave = LeaveRecord(
                        employee_id=emp.id,
                        leave_type=random.choice(leave_types),
                        start_date=leave_start,
                        end_date=leave_end,
                        days=leave_days,
                        reason='系统模拟数据',
                        status=random.choice(['已批准', '已批准', '已批准', '待审批']),
                        source='OA系统'
                    )
                    leave_records.append(leave)
                    self.db.add(leave)
        
        self.db.commit()
        log_system_event('data_collector', 'collect_leave', f'完成采集请假数据，共{len(leave_records)}条')
        return leave_records
    
    def collect_tickets(self, start_date: date = None, days: int = 30) -> List[Ticket]:
        if start_date is None:
            start_date = date.today() - timedelta(days=days)
        
        log_system_event('data_collector', 'collect_tickets', f'开始采集最近{days}天的工单数据')
        
        employees = self.db.query(Employee).filter(Employee.is_active == True).all()
        ticket_titles = [
            '系统登录问题', '网络连接故障', '申请权限开通', '设备报修',
            '软件安装请求', '数据查询异常', '流程审批问题', '账户解锁申请',
            '邮箱配置问题', '打印设备故障', 'VPN连接问题', '文件恢复申请'
        ]
        tickets = []
        
        for emp in employees:
            if random.random() < 0.5:
                num_tickets = random.randint(1, 5)
                for _ in range(num_tickets):
                    created = start_date + timedelta(days=random.randint(0, days))
                    resolved = created + timedelta(days=random.randint(0, 5)) if random.random() < 0.8 else None
                    resolution_hours = None
                    if resolved:
                        resolution_hours = (datetime.combine(resolved, datetime.min.time()) - 
                                          datetime.combine(created, datetime.min.time())).total_seconds() / 3600
                    
                    ticket = Ticket(
                        employee_id=emp.id,
                        ticket_no=f'TKT{uuid.uuid4().hex[:10].upper()}',
                        title=random.choice(ticket_titles),
                        description='系统模拟工单描述',
                        priority=random.choice(['低', '中', '高', '紧急']),
                        status='已解决' if resolved else '处理中',
                        created_date=created,
                        resolved_date=resolved,
                        resolution_hours=resolution_hours,
                        sentiment_score=random.uniform(-0.5, 0.8),
                        source='工单系统'
                    )
                    tickets.append(ticket)
                    self.db.add(ticket)
        
        self.db.commit()
        log_system_event('data_collector', 'collect_tickets', f'完成采集工单数据，共{len(tickets)}条')
        return tickets
    
    def collect_all_data(self, target_date: date = None) -> Dict:
        if target_date is None:
            target_date = date.today()
        
        log_system_event('data_collector', 'collect_all', f'开始全量数据采集，目标日期：{target_date}')
        
        results = {}
        
        results['attendance'] = self.collect_attendance(target_date)
        
        if target_date.day == 1:
            period = f'{target_date.year}-{target_date.month - 1 if target_date.month > 1 else 12}'
            results['performance'] = self.collect_performance(period)
        
        results['leave'] = self.collect_leave_records(target_date - timedelta(days=30), 30)
        results['tickets'] = self.collect_tickets(target_date - timedelta(days=30), 30)
        
        log_system_event('data_collector', 'collect_all', '全量数据采集完成')
        return results
