<template>
  <div>
    <PageHeader title="仪表盘" subtitle="自选股行情与最新投资建议" />

    <el-row :gutter="16">
      <el-col :span="16">
        <el-card class="page-card" shadow="never">
          <template #header>
            <div class="card-head">
              <span>自选股行情</span>
              <div class="add-form">
                <el-input v-model="newSymbol" placeholder="代码 如 600519" size="small" style="width:140px" />
                <el-button type="primary" size="small" @click="addSymbol">添加</el-button>
              </div>
            </div>
          </template>
          <el-table :data="quotes" stripe @row-click="goStock" class="quote-table">
            <el-table-column prop="symbol" label="代码" width="110" />
            <el-table-column prop="name" label="名称" min-width="100" />
            <el-table-column prop="price" label="最新价" width="100">
              <template #default="{ row }">
                {{ row.price != null ? Number(row.price).toFixed(2) : '—' }}
              </template>
            </el-table-column>
            <el-table-column label="涨跌幅" width="100">
              <template #default="{ row }">
                <span v-if="row.change_pct != null" :class="row.change_pct >= 0 ? 'up' : 'down'">
                  {{ row.change_pct >= 0 ? '+' : '' }}{{ Number(row.change_pct).toFixed(2) }}%
                </span>
                <span v-else class="muted">—</span>
              </template>
            </el-table-column>
            <el-table-column prop="source" label="源" width="72" />
            <el-table-column label="" width="72">
              <template #default="{ row }">
                <el-button type="danger" link size="small" @click.stop="removeSymbol(row.symbol)">移除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="page-card" shadow="never">
          <template #header>最新投资建议</template>
          <AdviceCard v-for="a in advice" :key="String(a.id)" :advice="a" />
          <el-empty v-if="!advice.length" description="暂无建议，可在个股页生成" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '../api/client'
import AdviceCard from '../components/AdviceCard.vue'
import PageHeader from '../components/PageHeader.vue'

const quotes = ref<Record<string, unknown>[]>([])
const advice = ref<Record<string, unknown>[]>([])
const newSymbol = ref('')
const router = useRouter()

function goStock(row: { symbol: string }) {
  router.push(`/stock/${encodeURIComponent(row.symbol)}`)
}

function mergeWatchlistQuotes(symbols: string[], quoteList: Record<string, unknown>[]) {
  const bySymbol = new Map(quoteList.map((q) => [String(q.symbol), q]))
  return symbols.map((sym) => {
    const q = bySymbol.get(sym)
    if (q) return q
    return { symbol: sym, name: '-', price: null, change_pct: null, source: '-', _pending: true }
  })
}

async function load() {
  try {
    const { data: w } = await api.get('/api/watchlist')
    const symbols: string[] = w.symbols || []
    const rawQuotes: Record<string, unknown>[] = w.quotes || []
    // 保留有行情的；行情失败的也显示代码，避免整张表空白
    quotes.value = mergeWatchlistQuotes(
      symbols,
      rawQuotes.filter((q) => !q.error),
    )
    if (symbols.length && !rawQuotes.some((q) => !q.error)) {
      ElMessage.warning('自选股行情暂不可用，请检查 mootdx/网络后点「同步数据」')
    }
  } catch {
    quotes.value = []
    ElMessage.error('加载自选股失败，请确认 API 服务已启动')
  }
  try {
    const { data: a } = await api.get('/api/advice', { params: { limit: 10 } })
    advice.value = a.data || []
  } catch {
    advice.value = []
  }
}

async function addSymbol() {
  if (!newSymbol.value.trim()) return
  await api.post('/api/watchlist/add', null, { params: { symbol: newSymbol.value.trim() } })
  ElMessage.success('已添加')
  newSymbol.value = ''
  await load()
}

async function removeSymbol(symbol: string) {
  await api.delete('/api/watchlist/remove', { params: { symbol } })
  ElMessage.success('已移除')
  await load()
}

onMounted(load)
</script>

<style scoped>
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.add-form {
  display: flex;
  gap: 8px;
}
.quote-table :deep(tbody tr) {
  cursor: pointer;
}
.muted {
  color: #94a3b8;
}
</style>
