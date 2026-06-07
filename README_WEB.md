# 员工心理健康监测系统 - Web版

> 企业级员工心理健康自动化监测与关怀干预平台 - 前后端分离架构

## 📋 系统架构

```
┌─────────────────┐    HTTP/REST    ┌─────────────────┐    Async    ┌─────────────┐
│   Vue 3 前端     │ ───────────────► │  FastAPI 后端    │ ──────────► │  SQLite DB  │
│  (管理后台)      │ ◄─────────────── │  (RESTful API)   │ ◄────────── │  (aiosqlite)│
└─────────────────┘                  └─────────────────┘             └─────────────┘
         │                                    │
         │                                    ├─ JWT 认证
         │                                    ├─ 连接池 (SQLAlchemy 2.0)
         │                                    ├─ 异步处理 (async/await)
         │                                    └─ 定时任务 (APScheduler)
         │
         └─ Element Plus UI
         └─ ECharts 数据可视化
         └─ Pinia 状态管理
```

## 🚀 快速开始

### 1. 环境要求

- Python >= 3.9
- Node.js >= 16
- npm >= 8

### 2. 启动后端服务

```bash
# 进入后端目录
cd backend

# 安装依赖
pip install -r ../requirements.txt

# 启动服务（默认端口 8000）
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

后端API文档: http://localhost:8000/docs

### 3. 启动前端服务

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器（默认端口 5173）
npm run dev
```

访问应用: http://localhost:5173

### 4. 默认账号

| 角色 | 用户名 | 密码 | 权限 |
|------|--------|------|------|
| 系统管理员 | admin | admin123 | 全部功能 |
| HR专员 | hr | hr123456 | 员工管理、报告查看 |
| EAP专员 | eap | eap123456 | 关怀任务、心理咨询 |

## 📁 项目结构

```
.
├── backend/                    # FastAPI 后端
│   ├── app.py                  # 主应用入口
│   ├── config.py               # 配置（Pydantic Settings）
│   ├── models.py               # 数据库模型（SQLAlchemy 2.0 异步）
│   ├── schemas.py              # Pydantic 请求/响应模型
│   ├── auth.py                 # JWT 认证与权限控制
│   ├── services.py             # 业务服务层（异步实现）
│   ├── pdf_exporter.py         # PDF 导出（reportlab）
│   ├── routers/                # API 路由
│   │   ├── auth.py             # 认证接口
│   │   ├── employee.py         # 员工/部门/数据导入接口
│   │   ├── stress.py           # 压力计算/关怀任务接口
│   │   └── reports.py          # 报告/咨询/导出接口
│   └── database/               # 数据库文件
│
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── views/              # 页面组件
│   │   │   ├── Login.vue       # 登录页
│   │   │   ├── Dashboard.vue   # 数据看板
│   │   │   ├── Employees.vue   # 员工管理
│   │   │   ├── StressRanking.vue  # 压力排行
│   │   │   ├── CareTasks.vue   # 关怀任务
│   │   │   ├── Counseling.vue  # 心理咨询
│   │   │   ├── Reports.vue     # 报告中心
│   │   │   └── DataSource.vue  # 数据管理
│   │   ├── layout/             # 布局组件
│   │   ├── router/             # 路由配置
│   │   ├── stores/             # Pinia 状态管理
│   │   ├── utils/              # 工具函数（axios封装）
│   │   └── styles/             # 全局样式
│   ├── package.json
│   └── vite.config.js
│
└── requirements.txt            # Python 依赖
```

## 🔌 核心 API 接口

### 认证接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/login` | 登录获取Token |
| GET | `/api/auth/me` | 获取当前用户信息 |
| PATCH | `/api/auth/change-password` | 修改密码 |

### 员工与部门

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/departments` | 获取部门列表 |
| GET | `/api/employees` | 分页查询员工 |
| POST | `/api/employees` | 添加员工 |
| PUT | `/api/employees/{id}` | 更新员工 |
| POST | `/api/data/generate-sample` | 生成模拟数据 |
| POST | `/api/data/import-csv` | CSV数据导入 |

### 压力与关怀

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/stress/calculate` | 计算员工压力指数 |
| GET | `/api/stress/ranking` | 压力排行TOP N |
| GET | `/api/dashboard/stats` | 仪表盘统计数据 |
| GET | `/api/care-tasks` | 关怀任务列表 |
| POST | `/api/care-tasks` | 创建关怀任务 |
| PATCH | `/api/care-tasks/{id}/start` | 开始处理 |
| PATCH | `/api/care-tasks/{id}/complete` | 完成任务 |
| PATCH | `/api/care-tasks/{id}/escalate` | 升级任务 |

### 报告与咨询

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/counselors` | 咨询师列表 |
| GET | `/api/counseling/appointments` | 预约列表 |
| POST | `/api/counseling/appointments` | 创建预约（匿名） |
| GET | `/api/reports/weekly` | 周报告列表 |
| POST | `/api/reports/weekly/generate` | 生成周报告 |
| GET | `/api/reports/weekly/{id}/pdf` | 下载周报告PDF |
| GET | `/api/reports/monthly` | 月报告列表 |
| POST | `/api/reports/monthly/generate` | 生成月报告 |
| GET | `/api/reports/monthly/{id}/pdf` | 下载月报告PDF |
| GET | `/api/reports/interventions/export/excel` | 导出干预记录Excel |
| GET | `/api/reports/interventions/export/pdf` | 导出干预记录PDF |

## ⚡ 高并发优化

### 1. 连接池配置

```python
# backend/config.py
# 同步引擎连接池配置
POOL_SIZE = 20
MAX_OVERFLOW = 40
POOL_RECYCLE = 3600
```

### 2. 异步处理

- 全部 API 使用 `async/await` 异步编程
- 数据库操作使用 `aiosqlite` 异步驱动
- SQLAlchemy 2.0 异步 ORM

### 3. 压测指南

#### 使用 locust 进行压测

```bash
# 安装 locust
pip install locust

# 编写压测脚本 locustfile.py
cat > locustfile.py << 'EOF'
from locust import HttpUser, task, between

class MentalHealthUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        # 登录获取 token
        response = self.client.post("/api/auth/login", data={
            "username": "admin",
            "password": "admin123"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    @task(3)
    def view_dashboard(self):
        self.client.get("/api/dashboard/stats", headers=self.headers)
    
    @task(2)
    def view_stress_ranking(self):
        self.client.get("/api/stress/ranking?top_n=20", headers=self.headers)
    
    @task(2)
    def view_employees(self):
        self.client.get("/api/employees?page=1&page_size=20", headers=self.headers)
    
    @task(1)
    def view_care_tasks(self):
        self.client.get("/api/care-tasks?page=1&page_size=20", headers=self.headers)
    
    @task(1)
    def calculate_stress(self):
        self.client.post("/api/stress/calculate", headers=self.headers)
EOF

# 启动 locust
locust -f locustfile.py --host=http://localhost:8000
```

访问: http://localhost:8089 开始压测

#### 使用 ab 简单压测

```bash
# 获取 token
TOKEN=$(curl -s -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123" | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 压测仪表盘接口
ab -n 1000 -c 100 -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/dashboard/stats
```

#### 预期性能指标

| 指标 | 目标值 | 说明 |
|------|--------|------|
| QPS | >= 500 | 500并发下 |
| 平均响应时间 | < 200ms | 简单查询 |
| 错误率 | < 0.1% | 正常压力下 |
| 连接池使用率 | < 80% | 峰值时 |

## 📊 PDF 导出

使用 `reportlab` 生成真正的 PDF 文档，支持：

- 中文字体自动检测（SimHei / Microsoft YaHei）
- 数据表格样式定制
- matplotlib 图表内嵌
- 三种 PDF 模板：
  - 周报告：部门压力趋势、高危占比、干预完成率
  - 月报告：月度效果统计、趋势分析、资源利用率
  - 干预记录：查询结果批量导出明细

## 📦 生产部署

### 后端部署 (Gunicorn + Uvicorn)

```bash
pip install gunicorn

# 多 worker 启动
gunicorn app:app -w 4 -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile access.log \
  --error-logfile error.log
```

### 前端部署

```bash
# 构建生产版本
npm run build

# 使用 nginx 部署 dist 目录
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        root /path/to/frontend/dist;
        try_files $uri $uri/ /index.html;
    }
    
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Docker 部署

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["gunicorn", "app:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

## ✅ 功能清单

- ✅ FastAPI 异步 RESTful API
- ✅ JWT 认证 + 角色权限控制
- ✅ SQLAlchemy 2.0 异步 ORM + 连接池
- ✅ 五维度压力指数计算引擎
- ✅ 高危员工自动关怀任务 + 升级机制
- ✅ 匿名心理咨询预约 + 智能匹配
- ✅ 周报/月报自动生成 + 可视化图表
- ✅ 真正的 PDF 导出 (reportlab)
- ✅ Excel 批量导出
- ✅ 模拟数据生成器
- ✅ CSV 数据导入
- ✅ Vue 3 + Element Plus 管理后台
- ✅ ECharts 数据可视化看板
- ✅ 员工管理、压力排行、关怀任务、心理咨询
- ✅ 报告查看与导出
- ✅ 高并发支持 (连接池 + 异步)
- ✅ 完整的压测指南

## 🧪 测试

```bash
# 后端 API 测试
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"

# 生成模拟数据
curl -X POST "http://localhost:8000/api/data/generate-sample?num_employees=50" \
  -H "Authorization: Bearer <your-token>"

# 计算压力指数
curl -X POST "http://localhost:8000/api/stress/calculate" \
  -H "Authorization: Bearer <your-token>"
```

## 📄 License

MIT License
