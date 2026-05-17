<template>
  <el-card class="page-card tick-card" shadow="never">
    <template #header>
      <div class="card-header-row">
        <span>分笔成交</span>
        <span class="header-actions">
          <el-tag v-if="live" type="danger" size="small" effect="plain">盘中实时</el-tag>
          <el-tag v-else-if="autoRefresh" type="success" size="small" effect="plain">自动刷新</el-tag>
          <el-tag v-else type="info" size="small" effect="plain">{{ dateLabel }}</el-tag>
          <el-button size="small" :loading="loading" @click="emit('refresh')">刷新</el-button>
        </span>
      </div>
    </template>

    <el-empty v-if="!ticks.length" :description="emptyHint" />
    <div v-else class="tick-table-wrap">
      <table class="tick-table">
        <thead>
          <tr>
            <th>时间</th>
            <th>价格</th>
            <th>量</th>
            <th>方向</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in ticks" :key="i" :class="sideClass(row.side)">
            <td>{{ row.time }}</td>
            <td class="price">{{ fmtPrice(row.price) }}</td>
            <td class="vol">{{ row.volume }}</td>
            <td class="side">{{ row.side }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="meta" class="tick-meta">
      <span>{{ meta }}</span>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'

export interface TickRow {
  time: string
  price: number
  volume: number
  num?: number
  side: string
}

export interface TickFeed {
  symbol?: string
  date?: string
  live?: boolean
  in_session?: boolean
  data?: TickRow[]
  source?: string
  timestamp?: string
}

const props = defineProps<{
  feed: TickFeed | null
  loading?: boolean
  autoRefresh?: boolean
  emptyHint?: string
}>()

const emit = defineEmits<{ refresh: [] }>()

const ticks = computed(() => props.feed?.data || [])
const live = computed(() => !!props.feed?.live)
const inSession = computed(() => !!props.feed?.in_session)

const dateLabel = computed(() => {
  const d = props.feed?.date
  return d ? `快照 ${d}` : '非交易时段'
})

const meta = computed(() => {
  const f = props.feed
  if (!f?.source) return ''
  const parts = [`来源 ${f.source}`]
  if (f.timestamp) {
    const t = new Date(f.timestamp)
    if (!Number.isNaN(t.getTime())) {
      parts.unshift(`更新 ${t.toLocaleTimeString('zh-CN', { hour12: false })}`)
    }
  }
  return parts.join(' · ')
})

function fmtPrice(v: number): string {
  if (!Number.isFinite(v)) return '-'
  return v.toFixed(2)
}

function sideClass(side: string): string {
  if (side === '买') return 'row-buy'
  if (side === '卖') return 'row-sell'
  return ''
}
</script>

<style scoped>
.tick-card {
  margin-bottom: 16px;
}
.card-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.tick-table-wrap {
  max-height: 320px;
  overflow-y: auto;
}
.tick-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.tick-table th {
  position: sticky;
  top: 0;
  background: var(--el-bg-color);
  color: var(--el-text-color-secondary);
  font-weight: 500;
  text-align: left;
  padding: 6px 8px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.tick-table td {
  padding: 4px 8px;
  font-variant-numeric: tabular-nums;
}
.tick-table .price {
  text-align: right;
}
.tick-table .vol,
.tick-table .side {
  text-align: right;
}
.row-buy .price,
.row-buy .side {
  color: var(--el-color-danger);
}
.row-sell .price,
.row-sell .side {
  color: var(--el-color-success);
}
.tick-meta {
  margin-top: 8px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
}
</style>
