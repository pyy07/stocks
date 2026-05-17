<template>
  <el-card class="page-card order-book-card" shadow="never">
    <template #header>
      <div class="card-header-row">
        <span>五档盘口</span>
        <span class="header-actions">
          <el-tag v-if="autoRefresh" type="success" size="small" effect="plain">自动刷新</el-tag>
          <el-button size="small" :loading="loading" @click="emit('refresh')">刷新</el-button>
        </span>
      </div>
    </template>

    <el-empty v-if="!book" description="暂无盘口数据" />
    <template v-else>
      <div class="last-price">
        <span class="label">最新</span>
        <span class="price">{{ fmtPrice(book.price) }}</span>
      </div>

      <div class="book-table">
        <div class="col asks">
          <div class="col-title sell">卖盘</div>
          <div v-for="row in asksDisplay" :key="'a' + row.level" class="row">
            <span class="lv">卖{{ row.level }}</span>
            <span class="pr">{{ fmtPrice(row.price) }}</span>
            <span class="vol">{{ fmtVol(row.volume) }}手</span>
          </div>
        </div>
        <div class="col bids">
          <div class="col-title buy">买盘</div>
          <div v-for="row in book.bids" :key="'b' + row.level" class="row">
            <span class="lv">买{{ row.level }}</span>
            <span class="pr">{{ fmtPrice(row.price) }}</span>
            <span class="vol">{{ fmtVol(row.volume) }}手</span>
          </div>
        </div>
      </div>

      <el-descriptions v-if="statEntries.length" :column="2" size="small" class="stats">
        <el-descriptions-item v-for="[k, v] in statEntries" :key="k" :label="k">
          {{ fmtStat(k, v) }}
        </el-descriptions-item>
      </el-descriptions>
      <div class="source">
        <span v-if="book.timestamp">更新 {{ fmtTime(book.timestamp) }}</span>
        <span>来源 {{ book.source }}</span>
      </div>
    </template>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'

export interface BookLevel {
  level: number
  price: number
  volume: number
}

export interface OrderBook {
  symbol?: string
  price?: number
  bids?: BookLevel[]
  asks?: BookLevel[]
  stats?: Record<string, unknown>
  source?: string
}

const props = defineProps<{
  book: OrderBook | null
  loading?: boolean
  autoRefresh?: boolean
}>()

const emit = defineEmits<{ refresh: [] }>()

const asksDisplay = computed(() => {
  const asks = [...(props.book?.asks || [])]
  return asks.sort((a, b) => b.level - a.level)
})

const statEntries = computed(() => {
  const s = props.book?.stats
  if (!s) return []
  return Object.entries(s).filter(([, v]) => v !== null && v !== undefined && v !== '')
})

function fmtTime(iso: string | undefined): string {
  if (!iso) return '-'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleTimeString('zh-CN', { hour12: false })
}

function fmtPrice(v: number | undefined): string {
  if (v === undefined || v === null || !Number.isFinite(v)) return '-'
  return v.toFixed(2)
}

function fmtStat(k: string, v: unknown): string {
  const n = Number(v)
  if (!Number.isFinite(n)) return String(v ?? '-')
  if (k === '额' && Math.abs(n) >= 1e8) return `${(n / 1e8).toFixed(2)}亿`
  if (k === '总手' && n >= 10000) return `${(n / 10000).toFixed(2)}万手`
  return String(n)
}

function fmtVol(v: number | undefined): string {
  if (v === undefined || v === null || !Number.isFinite(v)) return '-'
  if (v >= 10000) return `${(v / 10000).toFixed(2)}万`
  return String(Math.round(v))
}
</script>

<style scoped>
.order-book-card {
  height: 100%;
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
.last-price {
  text-align: center;
  margin-bottom: 12px;
  padding: 8px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
}
.last-price .label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-right: 8px;
}
.last-price .price {
  font-size: 22px;
  font-weight: 700;
  color: var(--el-color-danger);
}
.book-table {
  font-size: 13px;
}
.col-title {
  font-weight: 600;
  margin-bottom: 6px;
  font-size: 12px;
}
.col-title.sell {
  color: var(--el-color-success);
}
.col-title.buy {
  color: var(--el-color-danger);
}
.asks {
  margin-bottom: 12px;
}
.row {
  display: grid;
  grid-template-columns: 36px 1fr 72px;
  gap: 4px;
  line-height: 1.8;
}
.row .lv {
  color: var(--el-text-color-secondary);
}
.row .pr {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.row .vol {
  text-align: right;
  color: var(--el-text-color-secondary);
  font-variant-numeric: tabular-nums;
}
.asks .row .pr {
  color: var(--el-color-success);
}
.bids .row .pr {
  color: var(--el-color-danger);
}
.stats {
  margin-top: 12px;
}
.source {
  margin-top: 8px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  display: flex;
  justify-content: space-between;
  gap: 8px;
}
</style>
