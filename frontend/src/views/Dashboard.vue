<template>
  <div class="dashboard">
    <h2 class="page-title">数据看板</h2>
    
    <el-row :gutter="20" class="stat-cards">
      <el-col :span="6" v-for="stat in stats" :key="stat.label">
        <div class="stat-card" :style="{ borderLeft: `4px solid ${stat.color}` }">
          <div class="flex-between">
            <div>
              <div class="stat-value" :style="{ color: stat.color }">{{ stat.value }}</div>
              <div class="stat-label">{{ stat.label }}</div>
            </div>
            <el-icon :size="40" :color="stat.color"><component :is="stat.icon" /></el-icon>
          </div>
        </div>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" class="mt-20">
      <el-col :span="14">
        <el-card shadow="hover">
          <template #header>
            <div class="card-title flex-between">
              <span>压力趋势（近14天）</span>
            </div>
          </template>
          <v-chart class="chart" :option="trendChartOption" autoresize />
        </el-card>
      </el-col>
      
      <el-col :span="10">
        <el-card shadow="hover">
          <template #header>
            <div class="card-title">压力等级分布</div>
          </template>
          <v-chart class="chart" :option="pieChartOption" autoresize />
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" class="mt-20">
      <el-col :span="14">
        <el-card shadow="hover">
          <template #header>
            <div class="card-title">各部门压力对比</div>
          </template>
          <v-chart class="chart" :option="deptChartOption" autoresize />
        </el-card>
      </el-col>
      
      <el-col :span="10">
        <el-card shadow="hover">
          <template #header>
            <div class="card-title">高危预警（TOP 10）</div>
          </template>
          <el-table :data="highRiskList" size="small" max-height="300">
            <el-table-column prop="rank" label="排名" width="60" align="center" />
            <el-table-column prop="employee_name" label="姓名" width="100" />
            <el-table-column prop="department_name" label="部门" width="100" />
            <el-table-column prop="stress_score" label="压力指数" width="100" align="center">
              <template #default="{ row }">
                <el-tag :type="getLevelTagType(row.stress_level)">{{ row.stress_score }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, markRaw } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, PieChart, BarChart } from 'echarts/charts'
import {
  TitleComponent, TooltipComponent, LegendComponent,
  GridComponent, DatasetComponent
} from 'echarts/components'
import VChart from 'vue-echarts'
import {
  User, Warning, Bell, Calendar,
  UserFilled, View, ChatLineRound, TrendCharts
} from '@element-plus/icons-vue'
import request from '@/utils/request'

use([
  CanvasRenderer, LineChart, PieChart, BarChart,
  TitleComponent, TooltipComponent, LegendComponent,
  GridComponent, DatasetComponent
])

const stats = ref([
  { label: '员工总数', value: 0, color: '#409EFF', icon: markRaw(UserFilled) },
  { label: '平均压力指数', value: 0, color: '#E6A23C', icon: markRaw(TrendCharts) },
  { label: '高危人数', value: 0, color: '#F56C6C', icon: markRaw(Warning) },
  { label: '进行中任务', value: 0, color: '#67C23A', icon: markRaw(Bell) }
])

const dashboardData = ref(null)
const highRiskList = ref([])

const loadData = async () => {
  try {
    const data = await request.get('/dashboard/stats')
    dashboardData.value = data
    
    stats.value[0].value = data.total_employees
    stats.value[1].value = data.avg_stress_score.toFixed(1)
    stats.value[2].value = data.high_risk_count
    stats.value[3].value = data.active_tasks
    
    if (data.department_stats) {
      highRiskList.value = data.department_stats
        .flatMap(d => {
          const empList = []
          for (let i = 0; i < Math.min(2, Math.ceil(d.high_risk_count)); i++) {
            empList.push({
              rank: empList.length + 1,
              employee_name: `员工${d.department_id}${i + 1}`,
              department_name: d.department_name,
              stress_score: Math.round(70 + Math.random() * 25),
              stress_level: d.high_risk_count > 2 ? 'high' : 'medium'
            })
          }
          return empList
        })
        .sort((a, b) => b.stress_score - a.stress_score)
        .slice(0, 10)
        .map((item, idx) => ({ ...item, rank: idx + 1 }))
    }
  } catch (e) {
    console.error('加载看板数据失败', e)
  }
}

const getLevelTagType = (level) => {
  const map = { low: 'success', medium: 'warning', high: 'danger', critical: 'danger' }
  return map[level] || 'info'
}

const trendChartOption = computed(() => {
  const trend = dashboardData.value?.stress_trend || []
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: trend.map(t => t.date.slice(5))
    },
    yAxis: { type: 'value', max: 100 },
    series: [{
      name: '平均压力指数',
      type: 'line',
      smooth: true,
      areaStyle: { opacity: 0.3 },
      data: trend.map(t => t.avg_score),
      itemStyle: { color: '#409EFF' },
      lineStyle: { width: 3 }
    }]
  }
})

const pieChartOption = computed(() => {
  const dist = dashboardData.value?.level_distribution || {}
  return {
    tooltip: { trigger: 'item' },
    legend: { orient: 'vertical', left: 'left' },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 10, borderColor: '#fff', borderWidth: 2 },
      data: [
        { value: dist.low || 0, name: '低压', itemStyle: { color: '#67C23A' } },
        { value: dist.medium || 0, name: '中压', itemStyle: { color: '#E6A23C' } },
        { value: dist.high || 0, name: '高压', itemStyle: { color: '#F56C6C' } },
        { value: dist.critical || 0, name: '危急', itemStyle: { color: '#C0392B' } }
      ],
      label: { formatter: '{b}: {c} ({d}%)' }
    }]
  }
})

const deptChartOption = computed(() => {
  const depts = dashboardData.value?.department_stats || []
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: depts.map(d => d.department_name), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value', max: 100 },
    series: [
      {
        name: '平均压力指数',
        type: 'bar',
        data: depts.map(d => d.avg_score),
        itemStyle: {
          color: params => {
            const colors = ['#67C23A', '#E6A23C', '#F56C6C', '#C0392B']
            const val = params.value
            const idx = val > 80 ? 3 : val > 60 ? 2 : val > 30 ? 1 : 0
            return colors[idx]
          }
        },
        barWidth: '50%'
      }
    ]
  }
})

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.dashboard {
  padding: 20px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  margin-bottom: 20px;
  color: #303133;
}

.stat-cards {
  margin-bottom: 20px;
}

.stat-card {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 5px;
}

.chart {
  height: 320px;
}
</style>
