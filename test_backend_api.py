import requests
import json

BASE_URL = "http://localhost:8000"

def test_api():
    print("=" * 60)
    print("后端API测试")
    print("=" * 60)
    
    # 1. 测试登录
    print("\n1. 测试登录...")
    res = requests.post(f"{BASE_URL}/api/auth/login", 
                        data={"username": "admin", "password": "admin123"})
    print(f"   状态码: {res.status_code}")
    if res.status_code != 200:
        print(f"   错误: {res.text}")
        return False
    result = res.json()
    token = result["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"   ✓ 登录成功，获取Token")
    
    # 2. 获取当前用户
    print("\n2. 获取当前用户...")
    res = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
    user = res.json()
    print(f"   ✓ 用户: {user['full_name']} ({user['username']}) - 角色: {user['role']}")
    
    # 3. 部门列表
    print("\n3. 获取部门列表...")
    res = requests.get(f"{BASE_URL}/api/departments", headers=headers)
    depts = res.json()
    print(f"   ✓ 部门数量: {len(depts)}")
    
    # 4. 生成模拟数据
    print("\n4. 生成模拟数据 (20个员工)...")
    res = requests.post(f"{BASE_URL}/api/data/generate-sample?num_employees=20", headers=headers)
    print(f"   状态码: {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        print(f"   ✓ {data.get('message', '成功')}")
    else:
        print(f"   警告: {res.text}")
    
    # 5. 员工列表
    print("\n5. 获取员工列表...")
    res = requests.get(f"{BASE_URL}/api/employees?page=1&page_size=5", headers=headers)
    data = res.json()
    print(f"   ✓ 员工总数: {data.get('total', 0)}, 当前页: {len(data.get('items', []))}")
    
    # 6. 仪表盘统计
    print("\n6. 仪表盘统计...")
    res = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=headers)
    data = res.json()
    print(f"   ✓ 员工总数: {data.get('total_employees', 0)}")
    print(f"   ✓ 平均压力指数: {data.get('avg_stress_score', 0)}")
    print(f"   ✓ 高危人数: {data.get('high_risk_count', 0)}")
    print(f"   ✓ 进行中任务: {data.get('active_tasks', 0)}")
    
    # 7. 计算压力指数
    print("\n7. 计算压力指数...")
    res = requests.post(f"{BASE_URL}/api/stress/calculate", headers=headers)
    print(f"   状态码: {res.status_code}")
    if res.status_code == 200:
        result = res.json()
        print(f"   ✓ {result.get('message', '计算完成')}")
    
    # 8. 压力排行
    print("\n8. 压力排行 TOP 10...")
    res = requests.get(f"{BASE_URL}/api/stress/ranking?top_n=10", headers=headers)
    ranking = res.json()
    print(f"   ✓ 排行数量: {len(ranking)}")
    if ranking:
        top1 = ranking[0]
        print(f"   ✓ TOP1: {top1.get('employee_name')} - 指数: {top1.get('stress_score')}")
    
    # 9. 为高危员工创建关怀任务
    print("\n9. 创建高危关怀任务...")
    res = requests.post(f"{BASE_URL}/api/care-tasks/create-for-high-risk", headers=headers)
    print(f"   状态码: {res.status_code}")
    if res.status_code == 200:
        result = res.json()
        print(f"   ✓ {result.get('message', '创建成功')}")
    
    # 10. 关怀任务列表
    print("\n10. 关怀任务列表...")
    res = requests.get(f"{BASE_URL}/api/care-tasks?page=1&page_size=10", headers=headers)
    data = res.json()
    print(f"   ✓ 任务总数: {data.get('total', 0)}")
    
    # 11. 咨询师列表
    print("\n11. 咨询师列表...")
    res = requests.get(f"{BASE_URL}/api/counselors", headers=headers)
    counselors = res.json()
    print(f"   ✓ 咨询师数量: {len(counselors)}")
    
    # 12. 生成周报告
    print("\n12. 生成周报告...")
    res = requests.post(f"{BASE_URL}/api/reports/weekly/generate", headers=headers)
    print(f"   状态码: {res.status_code}")
    if res.status_code == 200:
        result = res.json()
        print(f"   ✓ {result.get('message', '生成成功')}")
    
    # 13. 周报告列表
    print("\n13. 周报告列表...")
    res = requests.get(f"{BASE_URL}/api/reports/weekly", headers=headers)
    reports = res.json()
    print(f"   ✓ 周报告数量: {len(reports)}")
    
    # 14. 生成月报告
    print("\n14. 生成月报告...")
    res = requests.post(f"{BASE_URL}/api/reports/monthly/generate", headers=headers)
    print(f"   状态码: {res.status_code}")
    if res.status_code == 200:
        result = res.json()
        print(f"   ✓ {result.get('message', '生成成功')}")
    
    # 15. 月报告列表
    print("\n15. 月报告列表...")
    res = requests.get(f"{BASE_URL}/api/reports/monthly", headers=headers)
    reports = res.json()
    print(f"   ✓ 月报告数量: {len(reports)}")
    
    # 16. 导出干预记录 (Excel)
    print("\n16. 导出干预记录 (Excel)...")
    res = requests.get(f"{BASE_URL}/api/reports/interventions/export?format=excel", headers=headers)
    print(f"   状态码: {res.status_code}, 内容大小: {len(res.content)} bytes")
    
    # 17. 测试PDF导出
    print("\n17. 导出干预记录 (PDF)...")
    res = requests.get(f"{BASE_URL}/api/reports/interventions/export?format=pdf", headers=headers)
    print(f"   状态码: {res.status_code}, 内容大小: {len(res.content)} bytes")
    
    print("\n" + "=" * 60)
    print("✅ 所有API测试完成！")
    print("=" * 60)
    return True

if __name__ == "__main__":
    try:
        test_api()
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
