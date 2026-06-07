<template>
  <div class="page">
    <div class="page-header flex-between">
      <h2 class="page-title">报告中心</h2>
    </div>
    
    <el-tabs v-model="activeTab">
      <el-tab-pane label="周报告" name="weekly">
        <div class="tab-content">
          <div class="actions mb-20" style="display: flex; gap: 10px;">
            <el-button type="primary" :icon="Plus" @click="generateWeekly">生成周报告</el-button>
            <el-button :icon="Refresh" @click="loadWeeklyReports">刷新</el-button>
          </div>
          
          <el-card shadow="hover">
            <el-table :data="weeklyReports" v-loading="loading" border stripe>
              <el-table-column prop="id" label="ID" width="60" />
              <el-table-column prop="week_start" label="开始日期" width="120" />
              <el-table-column prop="week_end" label="结束日期" width="120" />
              <el-table-column prop="department_name" label="部门" width="120" />
              <el-table-column prop="avg_stress_score" label="平均压力指数" width="130" align="center" />
              <el-table-column prop="high_risk_count" label="高危人数" width="100" align="center" />
              <el-table-column prop="high_risk_ratio" label="高危占比" width="100" align="center">
                <template #default="{ row }">
                  {{ (row.high_risk_ratio * 100).toFixed(1) }}%
                </template>
              </el-table-column>
              <el-table-column prop="intervention_completion_rate" label="干预完成率" width="110" align="center">
                <template #default="{ row }">
                  {{ ((row.intervention_completion_rate || 0) * 100).toFixed(1) }}%
                </template>
              </el-table-column>
              <el-table-column label="操作" width="150" fixed="right">
                <template #default="{ row }">
                  <el-button link type="primary" size="small" @click="viewWeekly(row)">查看</el-button>
                  <el-button link type="success" size="small" @click="downloadWeeklyPDF(row)">下载PDF</el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </div>
      </el-tab-pane>
      
      <el-tab-pane label="月报告" name="monthly">
        <div class="tab-content">
          <div class="actions mb-20" style="display: flex; gap: 10px;">
            <el-button type="primary" :icon="Plus" @click="generateMonthly">生成月报告</el-button>
            <el-button :icon="Refresh" @click="loadMonthlyReports">刷新</el-button>
          </div>
          
          <el-card shadow="hover">
            <el-table :data="monthlyReports" v-loading="loading" border stripe>
              <el-table-column prop="id" label="ID" width="60" />
              <el-table-column prop="month" label="月份" width="120" />
              <el-table-column prop="avg_stress_score" label="平均压力指数" width="130" align="center" />
              <el-table-column prop="total_interventions" label="干预总数" width="100" align="center" />
              <el-table-column prop="intervention_effect_score" label="效果评分" width="110" align="center" />
              <el-table-column prop="total_counseling_sessions" label="咨询次数" width="110" align="center" />
              <el-table-column label="操作" width="150" fixed="right">
                <template #default="{ row }">
                  <el-button link type="primary" size="small" @click="viewMonthly(row)">查看</el-button>
                  <el-button link type="success" size="small" @click="downloadMonthlyPDF(row)">下载PDF</el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </div>
      </el-tab-pane>
      
      <el-tab-pane label="干预记录导出" name="export">
        <div class="tab-content">
          <el-card shadow="hover">
            <template #header>
              <div class="card-title">查询并导出干预记录</div>
            </template>
            
            <el-form :inline="true" :model="queryForm" class="query-form mb-20">
              <el-form-item label="员工ID">
                <el-input v-model="queryForm.employee_id" placeholder="员工ID" clearable style="width: 150px;" />
              </el-form-item>
              <el-form-item label="部门">
                <el-select v-model="queryForm.department_id" placeholder="选择部门" clearable style="width: 150px;">
                  <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
                </el-select>
              </el-form-item>
              <el-form-item label="压力等级">
                <el-select v-model="queryForm.stress_level" placeholder="全部" clearable style="width: 120px;">
                  <el-option label="低压" value="low" />
                  <el-option label="中压" value="medium" />
                  <el-option label="高压" value="high" />
                  <el-option label="危急" value="critical" />
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" :icon="Search" @click="queryInterventions">查询</el-button>
                <el-button :icon="Refresh" @click="resetQuery">重置</el-button>
              </el-form-item>
            </el-form>
            
            <div class="actions mb-20" style="display: flex; gap: 10px;">
              <el-button type="success" :icon="Download" @click="exportExcel">导出Excel</el-button>
              <el-button type="warning" :icon="Document" @click="exportPDF">导出PDF</el-button>
            </div>
            
            <el-table :data="interventionRecords" v-loading="loading" border stripe max-height="400">
              <el-table-column prop="id" label="ID" width="60" />
              <el-table-column prop="employee_id" label="员工ID" width="100" />
              <el-table-column prop="employee_name" label="姓名" width="100" />
              <el-table-column prop="department_name" label="部门" width="120" />
              <el-table-column prop="stress_score" label="压力指数" width="100" align="center" />
              <el-table-column prop="stress_level" label="等级" width="80" align="center">
                <template #default="{ row }">
                  <el-tag size="small" :type="getLevelTagType(row.stress_level)">{{ getLevelText(row.stress_level) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="intervention_type" label="干预类型" width="120" />
              <el-table-column prop="task_status" label="任务状态" width="100" />
              <el-table-column prop="created_at" label="创建时间" width="160" />
            </el-table>
          </el-card>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus, Refresh, Search, Download, Document } from '@element-plus/icons-vue'
import request from '@/utils/request'

const activeTab = ref('weekly')
const loading = ref(false)
const weeklyReports = ref([])
const monthlyReports = ref([])
const interventionRecords = ref([])
const departments = ref([])

const queryForm = reactive({
  employee_id: '',
  department_id: null,
  stress_level: ''
})

const getLevelTagType = (level) => {
  const map = { low: 'success', medium: 'warning', high: 'danger', critical: 'danger' }
  return map[level] || 'info'
}

const getLevelText = (level) => {
  const map = { low: '低压', medium: '中压', high: '高压', critical: '危急' }
  return map[level] || level
}

const loadDepartments = async () => {
  try {
    const res = await request.get('/departments')
    departments.value = res
  } catch (e) {
    console.error(e)
  }
}

const loadWeeklyReports = async () => {
  loading.value = true
  try {
    const res = await request.get('/reports/weekly')
    weeklyReports.value = res.items || res.data || []
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const loadMonthlyReports = async () => {
  loading.value = true
  try {
    const res = await request.get('/reports/monthly')
    monthlyReports.value = res.items || res.data || []
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const generateWeekly = async () => {
  loading.value = true
  try {
    await request.post('/reports/weekly/generate')
    ElMessage.success('周报告生成成功')
    loadWeeklyReports()
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const generateMonthly = async () => {
  loading.value = true
  try {
    await request.post('/reports/monthly/generate')
    ElMessage.success('月报告生成成功')
    loadMonthlyReports()
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const viewWeekly = (row) => {
  window.open(`/api/reports/weekly/${row.id}`, '_blank')
}

const viewMonthly = (row) => {
  window.open(`/api/reports/monthly/${row.id}`, '_blank')
}

const downloadWeeklyPDF = (row) => {
  window.open(`/api/reports/weekly/${row.id}/pdf`, '_blank')
}

const downloadMonthlyPDF = (row) => {
  window.open(`/api/reports/monthly/${row.id}/pdf`, '_blank')
}

const queryInterventions = async () => {
  loading.value = true
  try {
    const params = { ...queryForm }
    Object.keys(params).forEach(k => !params[k] && params[k] !== 0 && delete params[k])
    const res = await request.get('/reports/interventions/export', { params })
    interventionRecords.value = res.records || res.data || []
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const resetQuery = () => {
  queryForm.employee_id = ''
  queryForm.department_id = null
  queryForm.stress_level = ''
}

const exportExcel = async () => {
  try {
    const params = { ...queryForm }
    Object.keys(params).forEach(k => !params[k] && params[k] !== 0 && delete params[k])
    
    const res = await request.get('/reports/interventions/export/excel', {
      params,
      responseType: 'blob'
    })
    
    const blob = new Blob([res])
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `干预记录_${new Date().toISOString().slice(0, 10)}.xlsx`
    a.click()
    window.URL.revokeObjectURL(url)
    ElMessage.success('Excel导出成功')
  } catch (e) {
    console.error(e)
  }
}

const exportPDF = async () => {
  try {
    const params = { ...queryForm }
    Object.keys(params).forEach(k => !params[k] && params[k] !== 0 && delete params[k])
    
    const res = await request.get('/reports/interventions/export/pdf', {
      params,
      responseType: 'blob'
    })
    
    const blob = new Blob([res])
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `干预记录_${new Date().toISOString().slice(0, 10)}.pdf`
    a.click()
    window.URL.revokeObjectURL(url)
    ElMessage.success('PDF导出成功')
  } catch (e) {
    console.error(e)
  }
}

onMounted(() => {
  loadDepartments()
  loadWeeklyReports()
  loadMonthlyReports()
})
</script>

<style scoped>
.page { padding: 20px; }
.page-header { margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 600; color: #303133; }
.tab-content { padding-top: 10px; }
</style>
