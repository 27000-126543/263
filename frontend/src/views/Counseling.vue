<template>
  <div class="page">
    <div class="page-header flex-between">
      <h2 class="page-title">心理咨询预约</h2>
      <div class="actions flex" style="gap: 10px;">
        <el-button type="primary" :icon="Plus" @click="showBookDialog = true">新建预约</el-button>
        <el-button :icon="Refresh" @click="loadData">刷新</el-button>
      </div>
    </div>
    
    <el-row :gutter="20">
      <el-col :span="8">
        <el-card shadow="hover" class="h-full">
          <template #header>
            <div class="card-title">咨询师列表</div>
          </template>
          <div class="counselor-list">
            <div
              v-for="c in counselors"
              :key="c.id"
              class="counselor-card"
              :class="{ active: selectedCounselor?.id === c.id }"
              @click="selectCounselor(c)"
            >
              <el-avatar :size="50" :src="c.avatar">{{ c.name?.charAt(0) }}</el-avatar>
              <div class="counselor-info">
                <div class="name">{{ c.name }}</div>
                <div class="specialty">{{ c.specialty }}</div>
                <div class="rating">
                  <el-rate v-model="c.rating" disabled show-score text-color="#ff9900" />
                </div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-title flex-between">
              <span>预约记录</span>
            </div>
          </template>
          
          <el-form :inline="true" :model="queryForm" class="query-form">
            <el-form-item label="状态">
              <el-select v-model="queryForm.status" placeholder="全部" clearable style="width: 150px;">
                <el-option label="待确认" value="pending" />
                <el-option label="已确认" value="confirmed" />
                <el-option label="已完成" value="completed" />
                <el-option label="已取消" value="cancelled" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
              <el-button :icon="Refresh" @click="resetQuery">重置</el-button>
            </el-form-item>
          </el-form>
          
          <el-table :data="appointments" v-loading="loading" border stripe size="small">
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="employee_alias" label="匿名代号" width="120" />
            <el-table-column prop="counselor_name" label="咨询师" width="100" />
            <el-table-column prop="appointment_time" label="预约时间" width="160" />
            <el-table-column prop="preferred_mode" label="方式" width="80">
              <template #default="{ row }">
                {{ row.preferred_mode === 'online' ? '线上' : '线下' }}
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100" align="center">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)" size="small">
                  {{ getStatusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="180" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="viewAppointment(row)">详情</el-button>
                <el-button v-if="row.status === 'pending'" link type="success" size="small" @click="confirmAppointment(row)">确认</el-button>
                <el-button v-if="row.status === 'confirmed'" link type="success" size="small" @click="completeAppointment(row)">完成</el-button>
                <el-button v-if="['pending', 'confirmed'].includes(row.status)" link type="danger" size="small" @click="cancelAppointment(row)">取消</el-button>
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
      </el-col>
    </el-row>
    
    <el-dialog v-model="showBookDialog" title="心理咨询预约" width="600px">
      <el-form :model="bookForm" :rules="bookRules" ref="bookFormRef" label-width="100px">
        <el-form-item label="咨询师" prop="counselor_id">
          <el-select v-model="bookForm.counselor_id" style="width: 100%;" placeholder="选择咨询师">
            <el-option v-for="c in counselors" :key="c.id" :label="c.name + ' - ' + c.specialty" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="预约时间" prop="appointment_time">
          <el-date-picker
            v-model="bookForm.appointment_time"
            type="datetime"
            placeholder="选择时间"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="咨询方式" prop="preferred_mode">
          <el-radio-group v-model="bookForm.preferred_mode">
            <el-radio label="online">线上</el-radio>
            <el-radio label="offline">线下</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="问题描述" prop="issue_description">
          <el-input v-model="bookForm.issue_description" type="textarea" :rows="3" placeholder="请描述您的问题（将匿名处理）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBookDialog = false">取消</el-button>
        <el-button type="primary" @click="submitBooking">提交预约</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import request from '@/utils/request'

const loading = ref(false)
const showBookDialog = ref(false)
const bookFormRef = ref()
const counselors = ref([])
const appointments = ref([])
const selectedCounselor = ref(null)

const queryForm = reactive({
  status: ''
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const bookForm = reactive({
  counselor_id: null,
  appointment_time: null,
  preferred_mode: 'online',
  issue_description: ''
})

const bookRules = {
  counselor_id: [{ required: true, message: '请选择咨询师', trigger: 'change' }],
  appointment_time: [{ required: true, message: '请选择预约时间', trigger: 'change' }],
  issue_description: [{ required: true, message: '请描述问题', trigger: 'blur' }]
}

const getStatusType = (s) => ({ pending: 'warning', confirmed: 'primary', completed: 'success', cancelled: 'info' })[s] || 'info'
const getStatusText = (s) => ({ pending: '待确认', confirmed: '已确认', completed: '已完成', cancelled: '已取消' })[s] || s

const loadCounselors = async () => {
  try {
    const res = await request.get('/counselors')
    counselors.value = Array.isArray(res) ? res : (res.data || [])
    if (counselors.value.length === 0) {
      counselors.value = [
        { id: 1, name: '李老师', specialty: '职场压力管理', rating: 4.8 },
        { id: 2, name: '王老师', specialty: '焦虑抑郁咨询', rating: 4.9 },
        { id: 3, name: '张老师', specialty: '人际关系困扰', rating: 4.7 },
        { id: 4, name: '陈老师', specialty: '职业发展规划', rating: 4.6 }
      ]
    }
  } catch (e) {
    counselors.value = [
      { id: 1, name: '李老师', specialty: '职场压力管理', rating: 4.8 },
      { id: 2, name: '王老师', specialty: '焦虑抑郁咨询', rating: 4.9 },
      { id: 3, name: '张老师', specialty: '人际关系困扰', rating: 4.7 },
      { id: 4, name: '陈老师', specialty: '职业发展规划', rating: 4.6 }
    ]
  }
}

const loadData = async () => {
  loading.value = true
  try {
    const params = { page: pagination.page, page_size: pagination.page_size, ...queryForm }
    Object.keys(params).forEach(k => !params[k] && params[k] !== 0 && delete params[k])
    
    const res = await request.get('/counseling/appointments', { params })
    appointments.value = res.items || res.data || []
    pagination.total = res.total || 0
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const resetQuery = () => {
  queryForm.status = ''
  pagination.page = 1
  loadData()
}

const selectCounselor = (c) => {
  selectedCounselor.value = c
}

const viewAppointment = (row) => {
  ElMessageBox.alert(
    `代号: ${row.employee_alias}\n咨询师: ${row.counselor_name}\n时间: ${row.appointment_time}\n问题: ${row.issue_description || '-'}`,
    '预约详情'
  )
}

const confirmAppointment = async (row) => {
  try {
    await request.patch(`/counseling/appointments/${row.id}/confirm`)
    ElMessage.success('已确认')
    loadData()
  } catch (e) {
    console.error(e)
  }
}

const completeAppointment = async (row) => {
  const { value } = await ElMessageBox.prompt('请输入咨询结果', '完成咨询', { inputType: 'textarea' })
  try {
    await request.patch(`/counseling/appointments/${row.id}/complete`, { notes: value })
    ElMessage.success('已完成')
    loadData()
  } catch (e) {
    console.error(e)
  }
}

const cancelAppointment = async (row) => {
  await ElMessageBox.confirm('确定取消此预约吗？', '提示', { type: 'warning' })
  try {
    await request.patch(`/counseling/appointments/${row.id}/cancel`)
    ElMessage.success('已取消')
    loadData()
  } catch (e) {
    console.error(e)
  }
}

const submitBooking = async () => {
  if (!bookFormRef.value) return
  await bookFormRef.value.validate(async (valid) => {
    if (!valid) return
    try {
      await request.post('/counseling/appointments', bookForm)
      ElMessage.success('预约提交成功（已匿名处理）')
      showBookDialog.value = false
      loadData()
    } catch (e) {
      console.error(e)
    }
  })
}

onMounted(() => {
  loadCounselors()
  loadData()
})
</script>

<style scoped>
.page { padding: 20px; }
.page-header { margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 600; color: #303133; }
.pagination { margin-top: 20px; justify-content: flex-end; display: flex; }

.counselor-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.counselor-card {
  display: flex;
  gap: 12px;
  padding: 12px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.counselor-card:hover {
  border-color: #409EFF;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.1);
}

.counselor-card.active {
  border-color: #409EFF;
  background: #ecf5ff;
}

.counselor-info {
  flex: 1;
}

.counselor-info .name {
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.counselor-info .specialty {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}
</style>
