<template>
  <div class="chart-wrap">
    <el-empty v-if="!hasData" description="暂无 K 线数据，请先同步行情" />
    <VChart v-else class="chart" :option="option" autoresize />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { CandlestickChart, LineChart } from 'echarts/charts'
import {
  DataZoomComponent,
  GridComponent,
  TooltipComponent,
  LegendComponent,
} from 'echarts/components'
import VChart from 'vue-echarts'

use([
  CanvasRenderer,
  CandlestickChart,
  LineChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  DataZoomComponent,
])

const props = defineProps<{ bars: Record<string, unknown>[] }>()

function num(v: unknown): number | null {
  if (v === null || v === undefined || v === '') return null
  const n = Number(v)
  return Number.isFinite(n) ? n : null
}

function formatAxisLabel(raw: string): string {
  const s = raw.trim()
  if (s.length <= 10) return s.slice(0, 10)
  const d = new Date(s.replace(' ', 'T'))
  if (Number.isNaN(d.getTime())) return s.slice(0, 16)
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  const hh = String(d.getHours()).padStart(2, '0')
  const mi = String(d.getMinutes()).padStart(2, '0')
  return `${mm}-${dd} ${hh}:${mi}`
}

const chartData = computed(() => {
  const rows = [...props.bars]
    .map((b) => {
      const raw = String(b.trade_date ?? '')
      return {
        sortKey: raw,
        label: formatAxisLabel(raw),
        open: num(b.open),
        high: num(b.high),
        low: num(b.low),
        close: num(b.close),
        ma20: num(b.ma20),
      }
    })
    .filter(
      (b) =>
        b.sortKey &&
        b.open !== null &&
        b.close !== null &&
        b.low !== null &&
        b.high !== null
    )
    .sort((a, b) => a.sortKey.localeCompare(b.sortKey))
  return rows
})

const hasData = computed(() => chartData.value.length > 0)

const option = computed(() => {
  const rows = chartData.value
  if (!rows.length) return {}

  const dates = rows.map((r) => r.label)
  // ECharts K 线: [开盘, 收盘, 最低, 最高]
  const ohlc = rows.map((r) => [r.open!, r.close!, r.low!, r.high!])
  const ma20 = rows.map((r) => r.ma20)

  const prices = rows.flatMap((r) => [r.open!, r.high!, r.low!, r.close!])
  const minP = Math.min(...prices)
  const maxP = Math.max(...prices)
  const pad = (maxP - minP) * 0.08 || 1

  return {
    animation: true,
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
    },
    legend: { data: ['K线', 'MA20'], top: 4 },
    grid: { left: 56, right: 24, top: 40, bottom: 72 },
    dataZoom: [
      { type: 'inside', start: 60, end: 100 },
      { type: 'slider', start: 60, end: 100, height: 22, bottom: 8 },
    ],
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: true,
      axisLine: { lineStyle: { color: '#cbd5e1' } },
    },
    yAxis: {
      scale: true,
      min: minP - pad,
      max: maxP + pad,
      splitLine: { lineStyle: { color: '#f1f5f9' } },
    },
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: ohlc,
        itemStyle: {
          color: '#ef4444',
          color0: '#22c55e',
          borderColor: '#ef4444',
          borderColor0: '#22c55e',
        },
      },
      {
        name: 'MA20',
        type: 'line',
        data: ma20,
        smooth: true,
        showSymbol: false,
        lineStyle: { width: 1.5, color: '#3b82f6' },
        connectNulls: false,
      },
    ],
  }
})
</script>

<style scoped>
.chart-wrap {
  width: 100%;
  min-height: 420px;
}
.chart {
  height: 420px;
  width: 100%;
}
</style>
