<template>
  <el-card v-loading="loading">
    <template #header>回测报告 {{ id }}</template>
    <el-descriptions v-if="run" :column="2" border>
      <el-descriptions-item label="策略">{{ run.strategy_name }}</el-descriptions-item>
      <el-descriptions-item label="区间">{{ run.start_date }} ~ {{ run.end_date }}</el-descriptions-item>
      <el-descriptions-item label="总收益">{{ run.metrics?.total_return }}</el-descriptions-item>
      <el-descriptions-item label="最大回撤">{{ run.metrics?.max_drawdown }}</el-descriptions-item>
      <el-descriptions-item label="夏普">{{ run.metrics?.sharpe }}</el-descriptions-item>
    </el-descriptions>
    <VChart v-if="equityOption" class="chart" :option="equityOption" autoresize />
    <el-table :data="run?.trades || []" style="margin-top:16px">
      <el-table-column prop="trade_date" label="日期" />
      <el-table-column prop="side" label="方向" />
      <el-table-column prop="price" label="价格" />
      <el-table-column prop="qty" label="数量" />
    </el-table>
  </el-card>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { api } from '../api/client'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent])

const props = defineProps<{ id: string }>()
const loading = ref(true)
const run = ref<Record<string, unknown> | null>(null)

const equityOption = computed(() => {
  const eq = (run.value?.equity as { trade_date: string; equity: number }[]) || []
  if (!eq.length) return null
  return {
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: eq.map((e) => String(e.trade_date).slice(0, 10)) },
    yAxis: { type: 'value' },
    series: [{ type: 'line', data: eq.map((e) => e.equity), smooth: true }],
  }
})

onMounted(async () => {
  const { data } = await api.get(`/api/backtest/${props.id}`)
  run.value = data
  loading.value = false
})
</script>

<style scoped>
.chart { height: 360px; }
</style>
