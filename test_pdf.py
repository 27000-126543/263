import requests
import json

r = requests.post('http://localhost:8000/api/auth/login', data={'username': 'admin', 'password': 'admin123'})
token = r.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}

# 获取周报告列表
r = requests.get('http://localhost:8000/api/reports/weekly', headers=headers)
print('Weekly reports status:', r.status_code)
if r.status_code == 200:
    reports = r.json()
    print('Total reports:', len(reports))
    if reports:
        first_report = reports[0]
        print('First report:', json.dumps(first_report, indent=2, ensure_ascii=False))
        report_id = first_report['id']
        
        # 下载PDF
        r = requests.get(f'http://localhost:8000/api/reports/{report_id}/download-pdf', headers=headers)
        print('PDF download status:', r.status_code)
        if r.status_code == 200:
            pdf_path = 'd:/新项目/263/test_output.pdf'
            with open(pdf_path, 'wb') as f:
                f.write(r.content)
            print(f'PDF saved to: {pdf_path}, size: {len(r.content)} bytes')
        else:
            print('PDF error:', r.text[:500])
