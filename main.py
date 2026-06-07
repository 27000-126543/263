import os
import sys
import time
from datetime import date, datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from models import init_db, get_db
from logger import logger, log_system_event
from data_collector import DataCollector
from stress_engine import StressEngine
from care_task_manager import CareTaskManager
from counseling_service import CounselingMatcher
from weekly_report import WeeklyReportGenerator
from advanced_features import TeamInterventionManager, MonthlyReportGenerator


class MentalHealthSystem:
    def __init__(self):
        self.scheduler = None
        self.is_running = False
        
        init_db()
        logger.info('数据库初始化完成')
        
        self.data_collector = DataCollector()
        self.stress_engine = StressEngine()
        self.care_task_manager = CareTaskManager()
        self.counseling_matcher = CounselingMatcher()
        self.weekly_report_generator = WeeklyReportGenerator()
        self.team_intervention_manager = TeamInterventionManager()
        self.monthly_report_generator = MonthlyReportGenerator()
    
    def daily_data_collection_job(self):
        log_system_event('scheduler', 'daily_job', '开始执行每日数据采集任务')
        try:
            today = date.today()
            
            self.data_collector.collect_attendance(today)
            
            if today.day == 1:
                self.data_collector.collect_performance()
            
            self.data_collector.collect_leave_records(today, 30)
            self.data_collector.collect_tickets(today, 30)
            
            stress_records = self.stress_engine.calculate_all_employees(today)
            
            care_tasks = self.care_task_manager.create_tasks_for_high_risk(today)
            
            self.care_task_manager.check_and_escalate_tasks()
            
            self.counseling_matcher.send_reminders()
            
            log_system_event(
                'scheduler', 'daily_job_complete',
                f'每日任务完成：{len(stress_records)}人压力评估，创建{len(care_tasks)}个关怀任务'
            )
            
        except Exception as e:
            logger.error(f'每日任务执行失败: {e}', exc_info=True)
            log_system_event('scheduler', 'daily_job_error', f'每日任务执行失败: {e}', level='error')
    
    def hourly_monitoring_job(self):
        log_system_event('scheduler', 'hourly_job', '开始执行每小时监控任务')
        try:
            escalated = self.care_task_manager.check_and_escalate_tasks()
            self.counseling_matcher.send_reminders()
            
            log_system_event(
                'scheduler', 'hourly_job_complete',
                f'每小时监控完成：{len(escalated)}个任务被升级/催办'
            )
        except Exception as e:
            logger.error(f'每小时监控任务执行失败: {e}', exc_info=True)
            log_system_event('scheduler', 'hourly_job_error', f'每小时监控任务执行失败: {e}', level='error')
    
    def weekly_report_job(self):
        log_system_event('scheduler', 'weekly_job', '开始执行每周报告生成任务')
        try:
            reports = self.weekly_report_generator.generate_weekly_report()
            interventions = self.team_intervention_manager.check_and_trigger_interventions()
            
            log_system_event(
                'scheduler', 'weekly_job_complete',
                f'每周任务完成：生成{len(reports)}份部门报告，触发{len(interventions)}个团队干预建议'
            )
        except Exception as e:
            logger.error(f'每周报告任务执行失败: {e}', exc_info=True)
            log_system_event('scheduler', 'weekly_job_error', f'每周报告任务执行失败: {e}', level='error')
    
    def monthly_report_job(self):
        log_system_event('scheduler', 'monthly_job', '开始执行月度报告生成任务')
        try:
            report = self.monthly_report_generator.generate_monthly_report()
            
            log_system_event(
                'scheduler', 'monthly_job_complete',
                f'月度任务完成：生成{report.year}年{report.month}月分析报告'
            )
        except Exception as e:
            logger.error(f'月度报告任务执行失败: {e}', exc_info=True)
            log_system_event('scheduler', 'monthly_job_error', f'月度报告任务执行失败: {e}', level='error')
    
    def start_scheduler(self):
        if self.is_running:
            logger.warning('调度器已在运行中')
            return
        
        self.scheduler = BackgroundScheduler(timezone='Asia/Shanghai')
        
        self.scheduler.add_job(
            self.daily_data_collection_job,
            trigger=CronTrigger(hour=2, minute=0),
            id='daily_data_collection',
            name='每日数据采集与压力评估',
            replace_existing=True
        )
        
        self.scheduler.add_job(
            self.hourly_monitoring_job,
            trigger=IntervalTrigger(hours=1),
            id='hourly_monitoring',
            name='每小时任务监控与催办',
            replace_existing=True
        )
        
        self.scheduler.add_job(
            self.weekly_report_job,
            trigger=CronTrigger(day_of_week='mon', hour=3, minute=0),
            id='weekly_report',
            name='每周一报告生成',
            replace_existing=True
        )
        
        self.scheduler.add_job(
            self.monthly_report_job,
            trigger=CronTrigger(day=1, hour=4, minute=0),
            id='monthly_report',
            name='每月1号月度报告',
            replace_existing=True
        )
        
        self.scheduler.start()
        self.is_running = True
        
        logger.info('=' * 60)
        logger.info('员工心理健康监测与关怀干预系统已启动')
        logger.info('定时任务已配置：')
        logger.info('  - 每日 02:00：数据采集与压力评估')
        logger.info('  - 每小时：任务监控与超时催办')
        logger.info('  - 每周一 03:00：周报告生成与团队干预检查')
        logger.info('  - 每月1号 04:00：月度分析报告生成')
        logger.info('=' * 60)
        
        log_system_event('system', 'start', '系统启动成功，调度器已运行')
    
    def stop_scheduler(self):
        if self.scheduler and self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info('系统调度器已停止')
            log_system_event('system', 'stop', '系统已停止')
    
    def initialize_demo_data(self, num_employees: int = 100):
        log_system_event('system', 'init_demo', f'开始初始化演示数据，员工数：{num_employees}')
        
        self.data_collector.initialize_sample_data(num_employees)
        
        from datetime import timedelta
        today = date.today()
        for i in range(14):
            target_date = today - timedelta(days=i)
            self.data_collector.collect_attendance(target_date)
        
        self.data_collector.collect_performance()
        self.data_collector.collect_leave_records(today, 90)
        self.data_collector.collect_tickets(today, 90)
        
        for i in range(14):
            target_date = today - timedelta(days=i)
            self.stress_engine.calculate_all_employees(target_date)
        
        log_system_event('system', 'init_demo_complete', '演示数据初始化完成')
        logger.info('演示数据初始化完成')
    
    def run_manual_daily_job(self):
        logger.info('手动执行每日任务...')
        self.daily_data_collection_job()
    
    def run_manual_weekly_job(self):
        logger.info('手动执行每周任务...')
        self.weekly_report_job()
    
    def run_manual_monthly_job(self):
        logger.info('手动执行月度任务...')
        self.monthly_report_job()
    
    def cleanup(self):
        self.stop_scheduler()
        self.data_collector.close()
        self.stress_engine.close()
        self.care_task_manager.close()
        self.counseling_matcher.close()
        self.weekly_report_generator.close()
        self.team_intervention_manager.close()
        self.monthly_report_generator.close()
        logger.info('系统资源已释放')


def main():
    system = MentalHealthSystem()
    
    try:
        if len(sys.argv) > 1:
            command = sys.argv[1].lower()
            
            if command == 'init':
                num_employees = int(sys.argv[2]) if len(sys.argv) > 2 else 100
                system.initialize_demo_data(num_employees)
                print(f'初始化完成，已创建{num_employees}名员工的演示数据')
            
            elif command == 'daily':
                system.run_manual_daily_job()
                print('每日任务执行完成')
            
            elif command == 'weekly':
                system.run_manual_weekly_job()
                print('每周任务执行完成')
            
            elif command == 'monthly':
                system.run_manual_monthly_job()
                print('月度任务执行完成')
            
            elif command == 'once':
                system.initialize_demo_data(100)
                system.run_manual_daily_job()
                system.run_manual_weekly_job()
                system.run_manual_monthly_job()
                print('完整流程执行完成')
            
            elif command == 'start':
                system.start_scheduler()
                print('系统已启动，按 Ctrl+C 停止')
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print('\n正在停止系统...')
            
            else:
                print('可用命令:')
                print('  init [num]  - 初始化演示数据 (默认100名员工)')
                print('  daily       - 手动执行每日任务')
                print('  weekly      - 手动执行每周任务')
                print('  monthly     - 手动执行月度任务')
                print('  once        - 执行完整流程（初始化+所有任务）')
                print('  start       - 启动定时任务调度器')
        else:
            print('员工心理健康监测与关怀干预系统')
            print('使用方法: python main.py <命令>')
            print('可用命令: init, daily, weekly, monthly, once, start')
    
    finally:
        system.cleanup()


if __name__ == '__main__':
    main()
