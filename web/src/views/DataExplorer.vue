<template>
  <div>
    <PageHeader
      title="DuckDB 数据浏览"
      :subtitle="meta ? `数据库: ${meta.path}` : ''"
    />

    <el-row :gutter="16" class="summary-row">
      <el-col :span="8">
        <el-card class="page-card" shadow="never">
          <template #header>按股票查询</template>
          <el-input
            v-model="symbolInput"
            placeholder="600519 或 600519.SH"
            clearable
            @keyup.enter="loadSummary"
          >
            <template #append>
              <el-button type="primary" :loading="summaryLoading" @click="loadSummary">查询</el-button>
            </template>
          </el-input>
          <el-descriptions v-if="summary" :column="1" border size="small" style="margin-top:16px">
            <el-descriptions-item label="股票池">
              <el-tag :type="summary.in_securities ? 'success' : 'info'" size="small">
                {{ summary.in_securities ? '已收录' : '未收录' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="日线条数">{{ summary.bars_daily_count }}</el-descriptions-item>
            <el-descriptions-item label="日线范围">
              {{ summary.bars_first_date || '-' }} ~ {{ summary.bars_last_date || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="5分钟条数">{{ summary.bars_5m_count }}</el-descriptions-item>
            <el-descriptions-item label="5分钟范围">
              {{ summary.bars_5m_first || '-' }} ~ {{ summary.bars_5m_last || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="建议记录">{{ summary.advice_count }}</el-descriptions-item>
            <el-descriptions-item label="事件记录">{{ summary.event_count }}</el-descriptions-item>
          </el-descriptions>
          <el-button
            v-if="summary?.symbol"
            type="primary"
            link
            style="margin-top:8px"
            @click="queryWithSymbol('bars')"
          >
            查看该股票 K 线数据 →
          </el-button>
        </el-card>
      </el-col>
      <el-col :span="16">
        <el-card class="page-card" shadow="never">
          <template #header>数据表概览</template>
          <el-table :data="meta?.tables || []" size="small" @row-click="onTableClick">
            <el-table-column prop="name" label="表名" width="160" />
            <el-table-column prop="row_count" label="行数" />
            <el-table-column label="操作" width="100">
              <template #default="{ row }">
                <el-button type="primary" link size="small">浏览</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-alert
      v-if="currentTable === 'bars' && barsByFreq['5m'] && filterFreq === '1d'"
      type="info"
      :closable="false"
      show-icon
      class="freq-hint"
      title="库中已有 5 分钟线数据"
      :description="`共 ${barsByFreq['5m']} 条，请在右上角周期下拉框选择「5分钟 5m」查看。`"
    />

    <el-card class="page-card table-explorer" shadow="never">
      <template #header>
        <div class="table-header">
          <span>表: {{ currentTable }}</span>
          <div class="filters">
            <el-input
              v-if="hasSymbolFilter"
              v-model="filterSymbol"
              placeholder="过滤 symbol"
              clearable
              style="width:160px"
              size="small"
            />
            <el-select
              v-if="currentTable === 'bars'"
              v-model="filterFreq"
              size="small"
              style="width:140px"
              @change="onFreqChange"
            >
              <el-option :label="`日线 1d (${barsByFreq['1d'] || 0})`" value="1d" />
              <el-option :label="`5分钟 5m (${barsByFreq['5m'] || 0})`" value="5m" />
            </el-select>
            <el-button type="primary" size="small" :loading="loading" @click="fetchRows">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table v-loading="loading" :data="rows" stripe max-height="480" size="small">
        <el-table-column
          v-for="col in columns"
          :key="col"
          :prop="col"
          :label="col"
          min-width="120"
          show-overflow-tooltip
        />
      </el-table>
      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="fetchRows"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '../api/client'
import PageHeader from '../components/PageHeader.vue'

interface TableMeta {
  name: string
  row_count: number
}

const meta = ref<{ path: string; tables: TableMeta[]; bars_by_freq?: Record<string, number> } | null>(
  null
)
const barsByFreq = computed(() => meta.value?.bars_by_freq || {})
const currentTable = ref('bars')
const rows = ref<Record<string, unknown>[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 100
const loading = ref(false)
const symbolInput = ref('600519.SH')
const filterSymbol = ref('')
const filterFreq = ref('1d')
const summary = ref<Record<string, unknown> | null>(null)
const summaryLoading = ref(false)

const hasSymbolFilter = computed(() =>
  ['bars', 'securities', 'events', 'advice_log', 'news_items', 'backtest_trades', 'orders'].includes(
    currentTable.value
  )
)

const columns = computed(() => {
  if (!rows.value.length) return []
  return Object.keys(rows.value[0])
})

async function loadMeta() {
  const { data } = await api.get('/api/db/meta')
  meta.value = data
}

async function loadSummary() {
  if (!symbolInput.value.trim()) return
  summaryLoading.value = true
  try {
    const { data } = await api.get('/api/db/symbol-summary', {
      params: { symbol: symbolInput.value.trim() },
    })
    summary.value = data
    filterSymbol.value = data.symbol as string
    ElMessage.success('查询完成')
  } catch {
    ElMessage.error('查询失败，请检查股票代码')
  } finally {
    summaryLoading.value = false
  }
}

async function fetchRows() {
  loading.value = true
  try {
    const { data } = await api.get('/api/db/query', {
      params: {
        table: currentTable.value,
        limit: pageSize,
        offset: (page.value - 1) * pageSize,
        symbol: filterSymbol.value || undefined,
        freq: currentTable.value === 'bars' ? filterFreq.value : undefined,
      },
    })
    rows.value = data.rows || []
    total.value = data.total || 0
  } catch {
    ElMessage.error('加载表数据失败')
  } finally {
    loading.value = false
  }
}

function onTableClick(row: TableMeta) {
  currentTable.value = row.name
  page.value = 1
  fetchRows()
}

function queryWithSymbol(table: string) {
  currentTable.value = table
  if (summary.value?.symbol) filterSymbol.value = String(summary.value.symbol)
  page.value = 1
  fetchRows()
}

function onFreqChange() {
  page.value = 1
  fetchRows()
}

onMounted(async () => {
  await loadMeta()
  await fetchRows()
})
</script>

<style scoped>
.summary-row {
  margin-bottom: 16px;
}
.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.filters {
  display: flex;
  gap: 8px;
  align-items: center;
}
.pager {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
.table-explorer {
  margin-top: 0;
}
.freq-hint {
  margin-bottom: 12px;
}
</style>
