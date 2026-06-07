# 企业级员工心理健康自动化监测与关怀干预系统

## 系统概述

这是一个企业级的员工心理健康监测与关怀干预自动化系统，采用前后端分离架构，通过多维度数据采集、智能压力评估、分级干预机制，实现员工心理健康的全流程管理。

- **后端**：FastAPI + SQLAlchemy 2.0（异步） + APScheduler
- **前端**：Vue 3 + Vite + Element Plus + ECharts
- **数据库**：SQLite（异步驱动 aiosqlite）
- **PDF导出**：ReportLab + Matplotlib（支持Windows/Linux中文字体自动检测）

## 功能特性

### 1. 数据看板 Dashboard
- 实时展示员工总数、平均压力指数、高危人数、进行中任务
- 压力趋势图（近14天）、压力等级分布饼图、各部门压力对比柱状图
- 高危员工预警列表

### 2. 员工管理
- 员工信息的增删改查
- 按部门、姓名、工号筛选
- 支持员工详情查看与编辑

### 3. 压力排行
- 全公司员工压力指数排名
- 支持按部门筛选
- 快速创建关怀任务
- 查看历史压力记录

### 4. 关怀任务管理
- 高危员工自动识别与任务创建
- 任务状态追踪（待处理/进行中/已完成/已升级）
- 24小时首次联系时限，超时自动升级
- 智能分配EAP专员

### 5. 心理咨询预约
- 匿名自助咨询预约
- 咨询师智能匹配（专长、经验、评分、空闲度）
- 预约状态管理
- 咨询后满意度评价

### 6. 报告中心
- 周报告自动生成（各部门压力均值、高危占比、干预完成率）
- 月报告统计分析
- 支持PDF导出（带中文支持）
- 支持Excel导出

### 7. 数据管理
- 一键生成模拟测试数据（可配置员工数量）
- CSV文件批量导入（员工、考勤、绩效、请假、工单数据）
- 导入模板说明

### 8. 权限管理
- 5种角色：系统管理员、HR、EAP专员、部门主管、员工
- JWT Token认证
- 基于角色的访问控制

## 项目结构

```
.
├── backend/                 # 后端项目
│   ├── app.py              # FastAPI应用入口
│   ├── config.py           # 配置文件
│   ├── auth.py             # 认证授权模块
│   ├── models.py           # 数据库模型
│   ├── schemas.py          # Pydantic模型
│   ├── database.py         # 数据库连接
│   ├── pdf_exporter.py     # PDF导出模块
│   ├── stress_engine.py    # 压力计算引擎
│   ├── routers/            # API路由
│   │   ├── auth.py
│   │   ├── employee.py
│   │   ├── stress.py
│   │   ├── counseling.py
│   │   ├── reports.py
│   │   └── data_import.py
│   ├── data/               # 数据库文件
│   └── reports/            # 生成的报告文件
│
├── frontend/               # 前端项目
│   ├── src/
│   │   ├── views/          # 页面组件
│   │   ├── components/     # 公共组件
│   │   ├── router/         # 路由配置
│   │   ├── stores/         # Pinia状态管理
│   │   └── utils/          # 工具函数
│   ├── package.json
│   └── vite.config.js
│
├── start.bat               # Windows一键启动脚本
├── start.sh                # Linux/Mac一键启动脚本
├── simple_stress_test.py   # 简易压测脚本
├── stress_test.py          # Locust压测脚本
└── README.md
```

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 16+
- npm 或 yarn

---

## 一键启动（推荐）

### Windows

双击运行 `start.bat`，或在命令行执行：

```batch
start.bat
```

### Linux / macOS

```bash
chmod +x start.sh
./start.sh
```

启动成功后：
- 前端地址：http://localhost:5173
- 后端API文档：http://localhost:8000/docs
- 默认账号：`admin` / `admin123`

---

## 手动启动

### 1. 启动后端服务

```bash
cd backend

# 安装Python依赖
pip install -r requirements.txt

# 启动服务（开发模式，自动重载）
uvicorn app:app --reload --port 8000

# 或生产模式
uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4
```

后端启动后访问：
- API文档（Swagger）：http://localhost:8000/docs
- ReDoc文档：http://localhost:8000/redoc

### 2. 启动前端服务

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 或构建生产版本
npm run build
```

前端启动后访问：http://localhost:5173

---

## 默认测试账号

| 角色 | 用户名 | 密码 | 权限 |
|------|--------|------|------|
| 系统管理员 | admin | admin123 | 全部权限 |
| HR | hr | hr123456 | 员工管理、报告查看、数据导入 |
| EAP专员 | eap | eap123456 | 关怀任务、心理咨询 |

---

## 功能验证指南

### 1. 数据初始化

登录系统后，进入「数据管理」页面：
- 点击「生成模拟数据」按钮，可生成指定数量的测试数据
- 或下载CSV模板，批量导入数据

### 2. 验证API接口

访问 http://localhost:8000/docs ，点击「Try it out」测试各接口：
- `POST /api/auth/login` - 登录获取Token
- `GET /api/dashboard/stats` - 获取看板数据
- `GET /api/employees` - 获取员工列表
- `GET /api/stress/ranking` - 获取压力排行
- `GET /api/reports/weekly` - 获取周报告列表
- `POST /api/reports/weekly/generate` - 生成周报告
- `GET /api/reports/{id}/download-pdf` - 下载PDF报告

### 3. 验证前端页面

登录后依次访问以下页面，确认数据正常加载：
- ✅ 数据看板 - 统计卡片、图表正常显示
- ✅ 员工管理 - 员工列表、筛选功能正常
- ✅ 压力排行 - 排名数据、操作按钮正常
- ✅ 关怀任务 - 任务列表、状态筛选正常
- ✅ 心理咨询 - 咨询师列表、预约功能正常
- ✅ 报告中心 - 周/月报告列表、PDF下载正常
- ✅ 数据管理 - 模拟数据生成、CSV上传正常

---

## 压力测试

### 方式一：简易压测（无需额外依赖，推荐）

```bash
# 语法：python simple_stress_test.py [并发数] [总请求数]
python simple_stress_test.py 20 200
```

输出示例：
```
======================================================================
  STRESS TEST RESULTS
======================================================================
  Total time:       8.52s
  Total requests:   200
  Successful:       198 (99.0%)
  Failed:           2 (1.0%)
  Requests/sec:     23.47
  Avg response:     852.31ms
======================================================================
```

### 方式二：Locust压测（专业级）

```bash
# 安装Locust
pip install locust

# 启动Web界面
locust -f stress_test.py --host=http://localhost:8000

# 或无界面模式
locust -f stress_test.py --host=http://localhost:8000 \
  --headless -u 100 -r 10 -t 5m
```

参数说明：
- `-u 100`：模拟100个并发用户
- `-r 10`：每秒新增10个用户
- `-t 5m`：运行5分钟

### 高并发优化建议

1. **数据库连接池**：已在 `database.py` 中配置
2. **异步处理**：所有IO操作使用 async/await
3. **使用Gunicorn**：
   ```bash
   pip install gunicorn
   gunicorn app:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
   ```
4. **使用Redis缓存**：热点数据（如看板统计）增加缓存层
5. **数据库升级**：生产环境建议使用PostgreSQL替代SQLite

---

## PDF中文字体说明

系统支持Windows和Linux环境下的中文字体自动检测：

### 自动检测的字体路径

- **Windows**：`C:/Windows/Fonts/msyh.ttc`（微软雅黑）、`C:/Windows/Fonts/simhei.ttf`（黑体）
- **Linux**：`/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc`（文泉驿正黑）
- **macOS**：`/System/Library/Fonts/PingFang.ttc`（苹方）

### 字体安装（Linux）

如果Linux环境缺少中文字体，可手动安装：

```bash
# Ubuntu/Debian
sudo apt-get install -y fonts-wqy-zenhei

# CentOS/RHEL
sudo yum install -y wqy-zenhei-fonts
```

如果未找到任何中文字体，系统会自动回退到 Helvetica（英文显示）。

---

## 核心算法

### 压力指数计算公式

```
总分 = 考勤因素×0.20 + 绩效因素×0.25 + 请假因素×0.15
     + 工单因素×0.15 + 历史趋势×0.25
```

压力等级划分：
- 低压：0-30
- 中压：30-60
- 高压：60-85
- 危急：85-100

### 咨询师匹配算法

```
匹配分 = 专长匹配(40%) + 经验分(20%) + 评分(20%) + 空闲度(20%)
```

---

## 定时任务

系统内置APScheduler定时任务：

- **每日02:00**：自动数据采集与压力评估
- **每小时**：任务监控与超时催办检查
- **每周一03:00**：周报告生成与团队干预检查
- **每月1号04:00**：月度分析报告生成

可在 `app.py` 中调整定时任务配置。

---

## 常见问题

### Q: 后端启动报错 `ModuleNotFoundError`
A: 确保已安装所有依赖：`pip install -r backend/requirements.txt`

### Q: 前端启动报错 `npm ERR!`
A: 删除 `node_modules` 和 `package-lock.json`，重新执行 `npm install`

### Q: PDF导出中文显示为方块
A: Windows默认有微软雅黑字体；Linux请安装文泉驿字体（见上文说明）

### Q: 如何修改数据库路径？
A: 编辑 `backend/config.py` 中的 `DATABASE_URL` 配置

### Q: 如何重置数据库？
A: 删除 `backend/data/mental_health_v2.db`，重启后端会自动重新初始化

---

## 技术栈

**后端**：
- FastAPI 0.104+
- SQLAlchemy 2.0（异步ORM）
- Pydantic v2
- APScheduler
- ReportLab（PDF生成）
- Matplotlib（图表）
- Pandas + OpenPyXL（Excel导出）

**前端**：
- Vue 3 + Vite
- Element Plus
- Pinia（状态管理）
- Vue Router
- ECharts（图表）
- Axios（HTTP请求）

---

## License

MIT
