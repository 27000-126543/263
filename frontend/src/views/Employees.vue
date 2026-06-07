<template>
  <div class="page">
    <div class="page-header flex-between">
      <h2 class="page-title">员工管理</h2>
      <div class="actions flex" style="gap: 10px;">
        <el-button type="primary" :icon="Plus" @click="showAddDialog = true">添加员工</el-button>
      </div>
    </div>
    
    <el-card shadow="hover">
      <el-form :inline="true" :model="queryForm" class="query-form">
        <el-form-item label="姓名">
          <el-input v-model="queryForm.keyword" placeholder="输入姓名/工号" clearable />
        </el-form-item>
        <el-form-item label="部门">
          <el-select v-model="queryForm.department_id" placeholder="选择部门" clearable style="width: 150px;">
            <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
          <el-button :icon="Refresh" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>
      
      <el-table :data="tableData" v-loading="loading" border stripe>
        <el-table-column prop="employee_no" label="员工编号" width="120" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="department_name" label="部门" width="120" />
        <el-table-column prop="position" label="职位" width="120" />
        <el-table-column prop="email" label="邮箱" />
        <el-table-column prop="phone" label="电话" width="130" />
        <el-table-column prop="is_active" label="状态" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '在职' : '离职' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="viewDetail(row)">详情</el-button>
            <el-button link type="primary" size="small" @click="editEmployee(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :page-sizes="[10, 20, 50, 100]"
        :total="pagination.total"
        layout="total, sizes, prev, pager, next, jumper"
        class="pagination"
        @size-change="loadData"
        @current-change="loadData"
      />
    </el-card>
    
    <el-dialog v-model="showAddDialog" :title="editingId ? '编辑员工' : '添加员工'" width="600px">
      <el-form :model="employeeForm" :rules="employeeRules" ref="employeeFormRef" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="员工编号" prop="employee_no">
              <el-input v-model="employeeForm.employee_no" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="姓名" prop="name">
              <el-input v-model="employeeForm.name" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="部门" prop="department_id">
              <el-select v-model="employeeForm.department_id" style="width: 100%;">
                <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="职位" prop="position">
              <el-input v-model="employeeForm.position" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="邮箱" prop="email">
              <el-input v-model="employeeForm.email" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="电话" prop="phone">
              <el-input v-model="employeeForm.phone" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="saveEmployee">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, Refresh } from '@element-plus/icons-vue'
import request from '@/utils/request'

const loading = ref(false)
const showAddDialog = ref(false)
const editingId = ref(null)
const employeeFormRef = ref()
const departments = ref([])
const tableData = ref([])

const queryForm = reactive({
  keyword: '',
  department_id: null
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const employeeForm = reactive({
  employee_no: '',
  name: '',
  department_id: null,
  position: '',
  email: '',
  phone: ''
})

const employeeRules = {
  employee_no: [{ required: true, message: '请输入员工编号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  department_id: [{ required: true, message: '请选择部门', trigger: 'change' }]
}

const loadDepartments = async () => {
  try {
    const res = await request.get('/departments')
    departments.value = res
  } catch (e) {
    console.error(e)
  }
}

const loadData = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      keyword: queryForm.keyword,
      department_id: queryForm.department_id
    }
    Object.keys(params).forEach(k => {
      if (!params[k] && params[k] !== 0) delete params[k]
    })
    
    const res = await request.get('/employees', { params })
    tableData.value = res.items || res.data || []
    pagination.total = res.total || 0
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const resetQuery = () => {
  queryForm.keyword = ''
  queryForm.department_id = null
  pagination.page = 1
  loadData()
}

const viewDetail = (row) => {
  ElMessageBox.alert(
    `员工编号: ${row.employee_no}\n姓名: ${row.name}\n部门: ${row.department_name}\n职位: ${row.position}\n邮箱: ${row.email}`,
    '员工详情'
  )
}

const editEmployee = (row) => {
  editingId.value = row.id
  Object.assign(employeeForm, row)
  showAddDialog.value = true
}

const saveEmployee = async () => {
  if (!employeeFormRef.value) return
  
  await employeeFormRef.value.validate(async (valid) => {
    if (!valid) return
    
    try {
      if (editingId.value) {
        await request.put(`/employees/${editingId.value}`, employeeForm)
        ElMessage.success('更新成功')
      } else {
        await request.post('/employees', employeeForm)
        ElMessage.success('添加成功')
      }
      showAddDialog.value = false
      loadData()
    } catch (e) {
      console.error(e)
    }
  })
}

onMounted(() => {
  loadDepartments()
  loadData()
})
</script>

<style scoped>
.page { padding: 20px; }
.page-header { margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 600; color: #303133; }
.pagination { margin-top: 20px; justify-content: flex-end; display: flex; }
</style>
