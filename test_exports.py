import requests
import os

BASE_URL = "http://localhost:8000"

def test_exports():
    print("测试报告和PDF导出...")
    
    # 登录
    res = requests.post(f"{BASE_URL}/api/auth/login", 
                        data={"username": "admin", "password": "admin123"})
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("✓ 登录成功")
    
    # 计算压力
    print("\n1. 计算压力指数...")
    res = requests.post(f"{BASE_URL}/api/stress/calculate", headers=headers)
    print(f"   ✓ {res.json().get('message', '')}")
    
    # 创建关怀任务
    print("\n2. 为高危员工创建关怀任务...")
    res = requests.post(f"{BASE_URL}/api/care-tasks/create-for-high-risk", headers=headers)
    print(f"   ✓ {res.json().get('message', '')}")
    
    # 生成周报告
    print("\n3. 生成周报告...")
    res = requests.post(f"{BASE_URL}/api/reports/weekly/generate", headers=headers)
    print(f"   状态码: {res.status_code}")
    if res.status_code == 200:
        print(f"   ✓ {res.json().get('message', '')}")
    
    # 获取周报告列表
    print("\n4. 获取周报告列表...")
    res = requests.get(f"{BASE_URL}/api/reports/weekly", headers=headers)
    reports = res.json()
    print(f"   ✓ 周报告数量: {len(reports)}")
    
    # 生成月报告
    print("\n5. 生成月报告...")
    res = requests.post(f"{BASE_URL}/api/reports/monthly/generate", headers=headers)
    print(f"   状态码: {res.status_code}")
    if res.status_code == 200:
        print(f"   ✓ {res.json().get('message', '')}")
    
    # 获取月报告列表
    print("\n6. 获取月报告列表...")
    res = requests.get(f"{BASE_URL}/api/reports/monthly", headers=headers)
    reports = res.json()
    print(f"   ✓ 月报告数量: {len(reports)}")
    
    # 导出干预记录 - Excel
    print("\n7. 导出干预记录 (Excel)...")
    res = requests.get(f"{BASE_URL}/api/reports/interventions/export?format=excel", headers=headers)
    print(f"   状态码: {res.status_code}")
    print(f"   文件大小: {len(res.content)} bytes")
    if res.status_code == 200 and len(res.content) > 0:
        print("   ✓ Excel导出成功")
    
    # 导出干预记录 - PDF
    print("\n8. 导出干预记录 (PDF)...")
    res = requests.get(f"{BASE_URL}/api/reports/interventions/export?format=pdf", headers=headers)
    print(f"   状态码: {res.status_code}")
    print(f"   文件大小: {len(res.content)} bytes")
    if res.status_code == 200 and len(res.content) > 0:
        print("   ✓ PDF导出成功")
        # 保存到本地测试
        with open("test_export.pdf", "wb") as f:
            f.write(res.content)
        print("   ✓ 已保存为 test_export.pdf")
    
    # 测试CSV导入 - 创建一个测试CSV
    print("\n9. 测试CSV导入...")
    import tempfile
    import csv
    
    csv_content = """工号,姓名,性别,年龄,职位,邮箱,电话,在职
EMP00100,测试员工1,男,30,工程师,test1@test.com,13800138000,True
EMP00101,测试员工2,女,28,设计师,test2@test.com,13800138001,True
"""
    
    files = {'file': ('test_employees.csv', csv_content, 'text/csv')}
    res = requests.post(
        f"{BASE_URL}/api/data/import-csv?data_type=employees",
        files=files,
        headers=headers
    )
    print(f"   状态码: {res.status_code}")
    if res.status_code == 200:
        result = res.json()
        print(f"   ✓ {result.get('message', '')}")
        print(f"   成功: {result.get('imported_count', 0)}, 失败: {result.get('failed_count', 0)}")
    
    print("\n✅ 所有导出和导入测试完成!")

if __name__ == "__main__":
    test_exports()
