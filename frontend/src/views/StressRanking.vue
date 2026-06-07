<template>
  <div class="page">
    <div class="page-header flex-between">
      <h2 class="page-title">压力排行</h2>
      <div class="actions flex" style="gap: 10px;">
        <el-select v-model="topN" style="width: 120px;">
          <el-option :value="10" label="TOP 10" />
          <el-option :value="20" label="TOP 20" />
          <el-option :value="50" label="TOP 50" />
        </el-select>
        <el-button type="primary" :icon="Refresh" @click="loadData">刷新</el-button>
      </div>
    </div>
    
    <el-card shadow="hover">
      <el-table :data="rankingData" v-loading="loading" border stripe>
        <el-table-column prop="rank" label="排名" width="80" align="center">
          <template #default="{ row }">
            <div class="rank-badge" :class="`rank-${row.rank}`">
              {{ row.rank }}
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="employee_name" label="姓名" width="120" />
        <el-table-column prop="employee_id" label="员工编号" width="120" />
        <el-table-column prop="department_name" label="部门" width="150" />
        <el-table-column prop="stress_score" label="压力指数" width="120" align="center">
          <template #default="{ row }">
            <span class="score" :class="`level-${row.stress_level}`">
              {{ row.stress_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="stress_level" label="风险等级" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="getLevelTagType(row.stress_level)" size="large">
              {{ getLevelText(row.stress_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="calculated_at" label="计算时间" width="180" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="viewHistory(row)">历史</el-button>
            <el-button link type="danger" size="small" @click="createTask(row)">创建关怀</el-button>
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
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import request from '@/utils/request'

const loading = ref(false)
const topN = ref(20)
const rankingData = ref([])

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const getLevelTagType = (level) => {
  const map = { low: 'success', medium: 'warning', high: 'danger', critical: 'danger' }
  return map[level] || 'info'
}

const getLevelText = (level) => {
  const map = { low: '低压', medium: '中压', high: '高压', critical: '危急' }
  return map[level] || level
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await request.get('/stress/ranking', { params: { top_n: topN.value } })
    const list = Array.isArray(res) ? res : (res.data || res.items || [])
    rankingData.value = list.map((item, idx) => ({
      ...item,
      rank: idx + 1,
      employee_name: item.employee_name || item.full_name || `员工${item.employee_id || idx}`,
      department_name: item.department_name || '未知部门',
      calculated_at: item.calculated_at || new Date().toISOString().slice(0, 19).replace('T', ' ')
    }))
    pagination.total = list.length
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const viewHistory = (row) => {
  ElMessageBox.alert(`员工: ${row.employee_name}\n压力指数: ${row.stress_score.toFixed(1)}\n等级: ${getLevelText(row.stress_level)}`, '压力详情')
}

const createTask = async (row) => {
  try {
    await request.post('/care-tasks', {
      employee_id: row.employee_id,
      reason: `压力指数${row.stress_score.toFixed(1)}，自动创建关怀任务`
    })
    ElMessage.success('关怀任务已创建')
  } catch (e) {
    console.error(e)
  }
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

.rank-badge {
  width: 32px;
  height: 32px;
  line-height: 32px;
  border-radius: 50%;
  display: inline-block;
  font-weight: bold;
  font-size: 14px;
}

.rank-1 { background: #FFD700; color: #fff; }
.rank-2 { background: #C0C0C0; color: #fff; }
.rank-3 { background: #CD7F32; color: #fff; }
.rank-4, .rank-5, .rank-6, .rank-7, .rank-8, .rank-9, .rank-10 {
  background: #f0f2f5;
  color: #606266;
}

.score {
  font-size: 18px;
  font-weight: bold;
}
</style>
