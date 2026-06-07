import requests

BASE_URL = "http://localhost:8000"

def test_quick():
    print("快速测试核心API...")
    
    # 登录
    res = requests.post(f"{BASE_URL}/api/auth/login", 
                        data={"username": "admin", "password": "admin123"})
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("✓ 登录成功")
    
    # 员工列表
    print("\n测试员工列表...")
    res = requests.get(f"{BASE_URL}/api/employees?page=1&page_size=5", headers=headers)
    print(f"  状态码: {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        print(f"  ✓ 员工总数: {data.get('total', 0)}")
    else:
        print(f"  错误: {res.text[:500]}")
        return
    
    # 仪表盘
    print("\n测试仪表盘...")
    res = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=headers)
    print(f"  状态码: {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        print(f"  ✓ 员工: {data.get('total_employees')}, 平均压力: {data.get('avg_stress_score')}")
    else:
        print(f"  错误: {res.text[:500]}")
    
    # 压力排行
    print("\n测试压力排行...")
    res = requests.get(f"{BASE_URL}/api/stress/ranking?top_n=10", headers=headers)
    print(f"  状态码: {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        print(f"  ✓ 排行数量: {len(data)}")
    else:
        print(f"  错误: {res.text[:500]}")
    
    # 关怀任务
    print("\n测试关怀任务...")
    res = requests.get(f"{BASE_URL}/api/care-tasks?page=1&page_size=10", headers=headers)
    print(f"  状态码: {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        print(f"  ✓ 任务总数: {data.get('total', 0)}")
    else:
        print(f"  错误: {res.text[:500]}")
    
    # 咨询师
    print("\n测试咨询师...")
    res = requests.get(f"{BASE_URL}/api/counselors", headers=headers)
    print(f"  状态码: {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        print(f"  ✓ 咨询师数量: {len(data)}")
    else:
        print(f"  错误: {res.text[:500]}")
    
    # 周报告
    print("\n测试周报告...")
    res = requests.get(f"{BASE_URL}/api/reports/weekly", headers=headers)
    print(f"  状态码: {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        print(f"  ✓ 周报告数量: {len(data)}")
    else:
        print(f"  错误: {res.text[:500]}")
    
    print("\n✅ 快速测试完成!")

if __name__ == "__main__":
    test_quick()
