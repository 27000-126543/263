<template>
  <div class="page">
    <div class="page-header flex-between">
      <h2 class="page-title">关怀任务</h2>
      <div class="actions flex" style="gap: 10px;">
        <el-button type="primary" :icon="Plus" @click="showAddDialog = true">新建任务</el-button>
        <el-button :icon="Refresh" @click="loadData">刷新</el-button>
      </div>
    </div>
    
    <el-card shadow="hover">
      <el-form :inline="true" :model="queryForm" class="query-form">
        <el-form-item label="状态">
          <el-select v-model="queryForm.status" placeholder="全部" clearable style="width: 150px;">
            <el-option label="待处理" value="pending" />
            <el-option label="处理中" value="in_progress" />
            <el-option label="已完成" value="completed" />
            <el-option label="已升级" value="escalated" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-select v-model="queryForm.priority" placeholder="全部" clearable style="width: 150px;">
            <el-option label="高" value="high" />
            <el-option label="中" value="medium" />
            <el-option label="低" value="low" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
          <el-button :icon="Refresh" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>
      
      <el-table :data="tableData" v-loading="loading" border stripe>
        <el-table-column prop="id" label="任务ID" width="80" />
        <el-table-column prop="employee_name" label="员工姓名" width="120" />
        <el-table-column prop="priority" label="优先级" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getPriorityType(row.priority)" size="small">
              {{ getPriorityText(row.priority) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="assigned_to" label="负责人" width="100" />
        <el-table-column prop="first_contact_deadline" label="首触时限" width="160" />
        <el-table-column prop="reason" label="原因" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="viewTask(row)">详情</el-button>
            <el-button v-if="row.status === 'pending'" link type="success" size="small" @click="startTask(row)">开始处理</el-button>
            <el-button v-if="row.status === 'in_progress'" link type="success" size="small" @click="completeTask(row)">完成</el-button>
            <el-button v-if="row.status === 'in_progress'" link type="warning" size="small" @click="escalateTask(row)">升级</el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :page-sizes="[10, 20, 50]"
        :total="pagination.total"
        layout="total, sizes, prev, pager, next"
        class="pagination"
        @size-change="loadData"
        @current-change="loadData"
      />
    </el-card>
    
    <el-dialog v-model="showAddDialog" title="新建关怀任务" width="600px">
      <el-form :model="taskForm" :rules="taskRules" ref="taskFormRef" label-width="100px">
        <el-form-item label="员工" prop="employee_id">
          <el-input v-model="taskForm.employee_id" placeholder="输入员工ID" />
        </el-form-item>
        <el-form-item label="优先级" prop="priority">
          <el-select v-model="taskForm.priority" style="width: 100%;">
            <el-option label="高" value="high" />
            <el-option label="中" value="medium" />
            <el-option label="低" value="low" />
          </el-select>
        </el-form-item>
        <el-form-item label="原因" prop="reason">
          <el-input v-model="taskForm.reason" type="textarea" :rows="3" placeholder="描述关怀原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="saveTask">创建</el-button>
      </template>
    </el-dialog>
    
    <el-dialog v-model="showDetailDialog" title="任务详情" width="600px">
      <div v-if="currentTask">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="任务ID">{{ currentTask.id }}</el-descriptions-item>
          <el-descriptions-item label="员工">{{ currentTask.employee_name }}</el-descriptions-item>
          <el-descriptions-item label="优先级">
            <el-tag :type="getPriorityType(currentTask.priority)">{{ getPriorityText(currentTask.priority) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(currentTask.status)">{{ getStatusText(currentTask.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="负责人">{{ currentTask.assigned_to || '-' }}</el-descriptions-item>
          <el-descriptions-item label="首触时限">{{ currentTask.first_contact_deadline || '-' }}</el-descriptions-item>
          <el-descriptions-item label="原因" :span="2">{{ currentTask.reason }}</el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import request from '@/utils/request'

const loading = ref(false)
const showAddDialog = ref(false)
const showDetailDialog = ref(false)
const taskFormRef = ref()
const currentTask = ref(null)
const tableData = ref([])

const queryForm = reactive({
  status: '',
  priority: ''
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const taskForm = reactive({
  employee_id: '',
  priority: 'high',
  reason: ''
})

const taskRules = {
  employee_id: [{ required: true, message: '请输入员工ID', trigger: 'blur' }],
  priority: [{ required: true, message: '请选择优先级', trigger: 'change' }],
  reason: [{ required: true, message: '请输入原因', trigger: 'blur' }]
}

const getPriorityType = (p) => ({ high: 'danger', medium: 'warning', low: 'success' })[p] || 'info'
const getPriorityText = (p) => ({ high: '高', medium: '中', low: '低' })[p] || p
const getStatusType = (s) => ({ pending: 'info', in_progress: 'warning', completed: 'success', escalated: 'danger' })[s] || 'info'
const getStatusText = (s) => ({ pending: '待处理', in_progress: '处理中', completed: '已完成', escalated: '已升级' })[s] || s

const loadData = async () => {
  loading.value = true
  try {
    const params = { page: pagination.page, page_size: pagination.page_size, ...queryForm }
    Object.keys(params).forEach(k => !params[k] && params[k] !== 0 && delete params[k])
    
    const res = await request.get('/care-tasks', { params })
    tableData.value = res.items || res.data || []
    pagination.total = res.total || 0
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const resetQuery = () => {
  queryForm.status = ''
  queryForm.priority = ''
  pagination.page = 1
  loadData()
}

const viewTask = (row) => {
  currentTask.value = row
  showDetailDialog.value = true
}

const startTask = async (row) => {
  try {
    await request.patch(`/care-tasks/${row.id}/start`)
    ElMessage.success('已开始处理')
    loadData()
  } catch (e) {
    console.error(e)
  }
}

const completeTask = async (row) => {
  const { value } = await ElMessageBox.prompt('请输入处理结果', '完成任务', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    inputType: 'textarea'
  })
  try {
    await request.patch(`/care-tasks/${row.id}/complete`, { notes: value })
    ElMessage.success('任务已完成')
    loadData()
  } catch (e) {
    console.error(e)
  }
}

const escalateTask = async (row) => {
  await ElMessageBox.confirm('确定要升级此任务吗？升级后将通知HR总监。', '提示', { type: 'warning' })
  try {
    await request.patch(`/care-tasks/${row.id}/escalate`)
    ElMessage.success('任务已升级')
    loadData()
  } catch (e) {
    console.error(e)
  }
}

const saveTask = async () => {
  if (!taskFormRef.value) return
  await taskFormRef.value.validate(async (valid) => {
    if (!valid) return
    try {
      await request.post('/care-tasks', taskForm)
      ElMessage.success('任务创建成功')
      showAddDialog.value = false
      loadData()
    } catch (e) {
      console.error(e)
    }
  })
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.page { padding: 20px; }
.page-header { margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 600; color: #303133; }
.pagination { margin-top: 20px; justify-content: flex-end; display: flex; }
</style>
