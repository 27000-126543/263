import os
import sys
from datetime import date, datetime, timedelta

from models import init_db, SessionLocal, Employee, Department, StressLevel, TaskStatus
from logger import logger
from data_collector import DataCollector
from stress_engine import StressEngine
from care_task_manager import CareTaskManager
from counseling_service import CounselingMatcher
from weekly_report import WeeklyReportGenerator
from advanced_features import TeamInterventionManager, MonthlyReportGenerator, QueryExporter


def run_tests():
    print('=' * 70)
    print('员工心理健康监测与关怀干预系统 - 功能测试')
    print('=' * 70)
    
    test_results = []
    
    def test_step(name, func):
        try:
            print(f'\n[测试] {name}...', end=' ')
            result = func()
            if result:
                print('✓ 通过')
                test_results.append((name, True, ''))
                return True
            else:
                print('✗ 失败')
                test_results.append((name, False, '返回False'))
                return False
        except Exception as e:
            print(f'✗ 异常: {str(e)}')
            test_results.append((name, False, str(e)))
            logger.error(f'测试失败 - {name}: {e}', exc_info=True)
            return False
    
    init_db()
    print('\n数据库初始化 ✓')
    
    db = SessionLocal()
    try:
        if db.query(Employee).count() == 0:
            print('\n正在创建测试数据...')
            collector = DataCollector()
            collector.initialize_sample_data(50)
            collector.close()
            print('测试数据创建完成 ✓')
        else:
            print('已有测试数据 ✓')
    finally:
        db.close()
    
    def test_1_data_collection():
        collector = DataCollector()
        today = date.today()
        
        attendances = collector.collect_attendance(today)
        assert len(attendances) > 0, '考勤数据采集失败'
        
        performances = collector.collect_performance()
        assert len(performances) > 0, '绩效数据采集失败'
        
        leaves = collector.collect_leave_records(today - timedelta(days=30), 30)
        
        tickets = collector.collect_tickets(today - timedelta(days=30), 30)
        
        collector.close()
        return True
    
    test_step('数据采集模块', test_1_data_collection)
    
    def test_2_stress_calculation():
        engine = StressEngine()
        today = date.today()
        
        db = SessionLocal()
        employees = db.query(Employee).filter(Employee.is_active == True).all()
        db.close()
        
        assert len(employees) > 0, '无员工数据'
        
        emp = employees[0]
        record = engine.calculate_stress_score(emp.id, today)
        
        assert record is not None, '压力记录创建失败'
        assert 0 <= record.stress_score <= 100, f'压力指数异常: {record.stress_score}'
        assert record.stress_level in StressLevel, f'压力等级异常: {record.stress_level}'
        
        all_records = engine.calculate_all_employees(today)
        assert len(all_records) > 0, '批量计算失败'
        
        high_risk = engine.get_high_risk_employees(today)
        
        engine.close()
        return True
    
    test_step('压力指数计算引擎', test_2_stress_calculation)
    
    def test_3_care_task_creation():
        manager = CareTaskManager()
        engine = StressEngine()
        today = date.today()
        
        tasks = manager.create_tasks_for_high_risk(today)
        
        db = SessionLocal()
        from models import CareTask
        all_tasks = db.query(CareTask).all()
        db.close()
        
        escalated = manager.check_and_escalate_tasks()
        
        manager.close()
        engine.close()
        return True
    
    test_step('关怀任务分配与升级', test_3_care_task_creation)
    
    def test_4_counseling_matching():
        matcher = CounselingMatcher()
        
        counselors = matcher.get_available_counselors('职场压力')
        assert isinstance(counselors, list), '咨询师列表格式错误'
        
        appointment = matcher.create_appointment(
            concern_type='职场压力',
            concern_description='工作压力较大，睡眠不好',
            is_anonymous=True
        )
        
        assert appointment is not None, '预约创建失败'
        assert appointment.match_score is not None, '匹配度未计算'
        
        confirmed = matcher.confirm_appointment(appointment.id)
        assert confirmed is not None, '预约确认失败'
        
        reminders = matcher.send_reminders()
        
        completed = matcher.complete_appointment(
            appointment.id,
            satisfaction_score=5,
            feedback='咨询师很专业，有帮助',
            post_stress_score=35.0
        )
        
        matcher.close()
        return True
    
    test_step('心理咨询预约与匹配', test_4_counseling_matching)
    
    def test_5_weekly_report():
        generator = WeeklyReportGenerator()
        
        reports = generator.generate_weekly_report(date.today())
        assert len(reports) > 0, '周报告生成失败'
        
        trend = generator.get_weekly_trend(weeks=4)
        assert isinstance(trend, dict), '趋势数据格式错误'
        
        generator.close()
        return True
    
    test_step('每周报告与可视化', test_5_weekly_report)
    
    def test_6_team_intervention():
        manager = TeamInterventionManager()
        
        interventions = manager.check_and_trigger_interventions()
        
        db = SessionLocal()
        from models import TeamIntervention, Employee
        pending = db.query(TeamIntervention).filter(
            TeamIntervention.status == 'pending'
        ).first()
        
        if pending:
            approver = db.query(Employee).first()
            if approver:
                manager.approve_intervention(pending.id, approver.id, '同意开展')
        
        db.close()
        manager.close()
        return True
    
    test_step('团队干预建议与审批', test_6_team_intervention)
    
    def test_7_monthly_report():
        generator = MonthlyReportGenerator()
        
        report = generator.generate_monthly_report()
        assert report is not None, '月度报告生成失败'
        assert report.avg_stress_score is not None, '平均压力指数缺失'
        
        generator.close()
        return True
    
    test_step('月度干预效果报告', test_7_monthly_report)
    
    def test_8_query_export():
        exporter = QueryExporter()
        
        records = exporter.query_intervention_records()
        assert isinstance(records, list), '查询结果格式错误'
        
        stress_history = exporter.query_stress_history()
        assert isinstance(stress_history, list), '压力历史格式错误'
        
        if records:
            excel_path = exporter.export_to_excel(records, 'test_intervention')
            assert os.path.exists(excel_path), 'Excel导出失败'
        
        logs = exporter.get_system_logs(limit=100)
        assert isinstance(logs, list), '日志查询格式错误'
        
        exporter.close()
        return True
    
    test_step('历史查询与数据导出', test_8_query_export)
    
    def test_9_concurrent_simulation():
        from concurrent.futures import ThreadPoolExecutor, as_completed
        import threading
        
        engine = StressEngine()
        today = date.today()
        
        db = SessionLocal()
        employee_ids = [e.id for e in db.query(Employee.id).filter(Employee.is_active == True).limit(20).all()]
        db.close()
        
        results = []
        lock = threading.Lock()
        
        def calculate_for_employee(emp_id):
            try:
                record = engine.calculate_stress_score(emp_id, today)
                with lock:
                    results.append(record)
                return True
            except Exception as e:
                print(f'并发错误 (员工 {emp_id}): {e}')
                return False
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(calculate_for_employee, emp_id) for emp_id in employee_ids]
            for future in as_completed(futures):
                future.result()
        
        assert len(results) == len(employee_ids), f'并发处理失败，期望{len(employee_ids)}，实际{len(results)}'
        
        engine.close()
        return True
    
    test_step('高并发场景模拟 (20人并行)', test_9_concurrent_simulation)
    
    print('\n' + '=' * 70)
    print('测试结果汇总')
    print('=' * 70)
    
    passed = sum(1 for _, success, _ in test_results if success)
    total = len(test_results)
    
    for name, success, error in test_results:
        status = '✓ 通过' if success else '✗ 失败'
        print(f'  {status} - {name}')
        if error and not success:
            print(f'      错误: {error}')
    
    print(f'\n总计: {passed}/{total} 通过 ({passed/total*100:.1f}%)')
    
    if passed == total:
        print('\n🎉 所有测试通过！系统功能正常。')
    else:
        print(f'\n⚠️  有 {total - passed} 项测试失败，请检查日志。')
    
    print('=' * 70)
    
    print('\n生成的文件目录:')
    from config import REPORT_DIR, EXPORT_DIR, LOG_DIR
    for dir_name, dir_path in [('报告', REPORT_DIR), ('导出', EXPORT_DIR), ('日志', LOG_DIR)]:
        if os.path.exists(dir_path):
            files = os.listdir(dir_path)
            print(f'  {dir_name} ({dir_path}): {len(files)} 个文件')
    
    return passed == total


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
