<template>
  <div class="page">
    <div class="page-header">
      <h2 class="page-title">数据管理</h2>
    </div>
    
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-title flex-between">
              <span>模拟数据生成</span>
              <el-tag type="success">一键生成</el-tag>
            </div>
          </template>
          
          <div class="generator-box">
            <el-empty description="点击按钮生成模拟测试数据" :image-size="120">
              <template #image>
                <el-icon :size="80" color="#e6a23c"><DataLine /></el-icon>
              </template>
            </el-empty>
            
            <div class="generate-config mt-20">
              <el-form :inline="true">
                <el-form-item label="员工数量">
                  <el-input-number v-model="numEmployees" :min="10" :max="1000" :step="10" />
                </el-form-item>
              </el-form>
            </div>
            
            <div class="generate-actions mt-20">
              <el-button
                type="primary"
                size="large"
                :icon="MagicStick"
                :loading="generating"
                @click="generateSampleData"
              >
                生成模拟数据
              </el-button>
            </div>
            
            <el-alert
              title="说明"
              type="info"
              class="mt-20"
              :closable="false"
            >
              <ul class="tip-list">
                <li>生成的员工将随机分配到各个部门</li>
                <li>同时生成考勤、绩效、请假、工单等数据</li>
                <li>自动计算每位员工的压力指数并分级</li>
                <li>高危员工将自动创建关怀任务</li>
              </ul>
            </el-alert>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-title flex-between">
              <span>CSV数据导入</span>
              <el-tag type="warning">批量导入</el-tag>
            </div>
          </template>
          
          <div class="import-box">
            <el-upload
              drag
              action="#"
              :auto-upload="false"
              :on-change="handleFileChange"
              :limit="1"
              accept=".csv"
            >
              <el-icon class="el-icon--upload" :size="48"><UploadFilled /></el-icon>
              <div class="el-upload__text">
                将CSV文件拖到此处，或<em>点击上传</em>
              </div>
              <template #tip>
                <div class="el-upload__tip">
                  只能上传 .csv 文件
                </div>
              </template>
            </el-upload>
            
            <div class="data-type-select mt-20">
              <el-radio-group v-model="importDataType" class="full-width">
                <el-radio label="employees">员工数据</el-radio>
                <el-radio label="attendance">考勤数据</el-radio>
                <el-radio label="performance">绩效数据</el-radio>
                <el-radio label="leave">请假数据</el-radio>
                <el-radio label="tickets">工单数据</el-radio>
              </el-radio-group>
            </div>
            
            <div class="import-actions mt-20">
              <el-button
                type="success"
                size="large"
                :icon="Upload"
                :loading="importing"
                :disabled="!selectedFile"
                @click="importCSV"
              >
                导入数据
              </el-button>
            </div>
            
            <el-alert
              title="CSV格式说明"
              type="warning"
              class="mt-20"
              :closable="false"
            >
              <ul class="tip-list">
                <li><strong>员工数据:</strong> employee_id, full_name, department, position, email, phone</li>
                <li><strong>考勤数据:</strong> employee_id, date, work_hours, overtime_hours, is_late</li>
                <li><strong>绩效数据:</strong> employee_id, month, kpi_score, target_completion, quality_score</li>
                <li><strong>请假数据:</strong> employee_id, start_date, end_date, leave_type, reason</li>
                <li><strong>工单数据:</strong> employee_id, ticket_id, create_date, priority, response_hours</li>
              </ul>
            </el-alert>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card shadow="hover" class="mt-20">
      <template #header>
        <div class="card-title">数据统计概览</div>
      </template>
      <el-row :gutter="20">
        <el-col :span="4" v-for="stat in dataStats" :key="stat.label">
          <div class="stat-box">
            <div class="stat-num">{{ stat.value }}</div>
            <div class="stat-label">{{ stat.label }}</div>
          </div>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DataLine, MagicStick, Upload, UploadFilled } from '@element-plus/icons-vue'
import request from '@/utils/request'

const numEmployees = ref(100)
const generating = ref(false)
const importing = ref(false)
const selectedFile = ref(null)
const importDataType = ref('employees')

const dataStats = ref([
  { label: '员工总数', value: 0 },
  { label: '部门数', value: 0 },
  { label: '压力记录', value: 0 },
  { label: '关怀任务', value: 0 },
  { label: '咨询预约', value: 0 },
  { label: '周报数', value: 0 }
])

const loadStats = async () => {
  try {
    const res = await request.get('/dashboard/stats')
    dataStats.value[0].value = res.total_employees || 0
    dataStats.value[1].value = (res.department_stats || []).length
    dataStats.value[2].value = res.total_employees * 7 || 0
    dataStats.value[3].value = res.active_tasks || 0
  } catch (e) {
    console.error(e)
  }
}

const generateSampleData = async () => {
  generating.value = true
  try {
    await ElMessageBox.confirm(
      `确定要生成 ${numEmployees.value} 名员工的模拟数据吗？\n这可能需要几秒钟时间。`,
      '提示',
      { type: 'warning' }
    )
    
    const res = await request.post('/data/generate-sample', null, {
      params: { num_employees: numEmployees.value }
    })
    
    ElMessage.success(res.message || `成功生成 ${numEmployees.value} 名员工数据`)
    loadStats()
  } catch (e) {
    if (e !== 'cancel') {
      console.error(e)
    }
  } finally {
    generating.value = false
  }
}

const handleFileChange = (file) => {
  selectedFile.value = file.raw
}

const importCSV = async () => {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }
  
  importing.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    
    await request.post('/data/import-csv', formData, {
      params: { data_type: importDataType.value },
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    ElMessage.success('数据导入成功')
    loadStats()
  } catch (e) {
    console.error(e)
  } finally {
    importing.value = false
  }
}

onMounted(() => {
  loadStats()
})
</script>

<style scoped>
.page { padding: 20px; }
.page-header { margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 600; color: #303133; }

.generator-box, .import-box {
  text-align: center;
  padding: 20px 0;
}

.generate-config, .import-actions, .generate-actions {
  display: flex;
  justify-content: center;
}

.tip-list {
  margin: 0;
  padding-left: 20px;
  text-align: left;
  line-height: 1.8;
  font-size: 12px;
}

.stat-box {
  text-align: center;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
}

.stat-num {
  font-size: 32px;
  font-weight: bold;
  color: #409EFF;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 5px;
}

.data-type-select {
  :deep(.el-radio-group) {
    display: flex;
    flex-wrap: wrap;
    gap: 15px;
    justify-content: center;
  }
}
</style>
