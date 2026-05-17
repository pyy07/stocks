<template>
  <div class="stock-page" v-loading="loading">
    <PageHeader :title="symbolDecoded" subtitle="K 线 · 盘口 · 分笔 · 基本面 · 消息面 · 投资建议">
      <template #actions>
        <el-button @click="$router.push('/')">返回</el-button>
        <el-button type="primary" link @click="$router.push('/data')">数据库</el-button>
      </template>
    </PageHeader>

    <!-- K 线 + 盘口 -->
    <el-row :gutter="16" class="chart-row">
      <el-col :xs="24" :lg="16">
        <el-card class="page-card chart-card" shadow="never">
          <template #header>
            <div class="card-header-row">
              <span>K 线</span>
              <el-radio-group v-model="barFreq" size="small" @change="loadBars">
                <el-radio-button value="1d">日线</el-radio-button>
                <el-radio-button value="5m">5分钟</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <KLineChart :bars="bars" />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="8">
        <OrderBookPanel
          :book="orderBook"
          :loading="orderBookLoading"
          :auto-refresh="orderBookPolling"
          @refresh="() => loadOrderBook(false)"
        />
      </el-col>
    </el-row>

    <TickTape
      :feed="tickFeed"
      :loading="tickLoading"
      :auto-refresh="tickPolling"
      :empty-hint="tickEmptyHint"
      @refresh="() => loadTicks(false)"
    />

    <!-- 基本面 + 投资建议 -->
    <el-row :gutter="16" class="info-row">
      <el-col :xs="24" :lg="12">
        <el-card class="page-card side-card" shadow="never">
          <template #header>基本面</template>
          <el-empty v-if="!fund" description="暂无基本面数据" />
          <template v-else>
            <el-descriptions :column="2" border size="small" class="fund-metrics">
              <el-descriptions-item label="PE(TTM)">{{ fmtNum(fund.pe_ttm) }}</el-descriptions-item>
              <el-descriptions-item label="PB">{{ fmtNum(fund.pb) }}</el-descriptions-item>
              <el-descriptions-item label="ROE(%)">{{ fmtNum(fund.roe) }}</el-descriptions-item>
              <el-descriptions-item label="财报更新">{{ fund.report_period || '-' }}</el-descriptions-item>
            </el-descriptions>
            <el-collapse v-if="fundSummary.length" class="fund-collapse">
              <el-collapse-item title="财务摘要" name="summary">
                <el-descriptions :column="1" border size="small">
                  <el-descriptions-item
                    v-for="item in fundSummary"
                    :key="item.label"
                    :label="item.label"
                  >
                    {{ item.value }}
                  </el-descriptions-item>
                </el-descriptions>
              </el-collapse-item>
            </el-collapse>
            <div class="fund-source">来源: {{ fund.source }}</div>
          </template>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12">
        <el-card class="page-card side-card" shadow="never">
          <template #header>
            <div class="card-header-row">
              <span>投资建议</span>
              <el-button size="small" type="primary" @click="genAdvice">生成</el-button>
            </div>
          </template>
          <el-empty v-if="!advice.length" description="暂无建议，点击生成" />
          <div v-else class="advice-list">
            <AdviceCard v-for="a in advice" :key="String(a.id)" :advice="a" />
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 消息面全宽 -->
    <MediaFeed
      :items="mediaItems"
      :news="mediaNews"
      :reports="mediaReports"
      :loading="mediaLoading"
      @refresh="loadMedia"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { api } from '../api/client'
import KLineChart from '../components/KLineChart.vue'
import AdviceCard from '../components/AdviceCard.vue'
import PageHeader from '../components/PageHeader.vue'
import MediaFeed from '../components/MediaFeed.vue'
import OrderBookPanel from '../components/OrderBookPanel.vue'
import TickTape from '../components/TickTape.vue'
import type { OrderBook } from '../components/OrderBookPanel.vue'
import type { TickFeed } from '../components/TickTape.vue'
import type { MediaItem } from '../components/MediaList.vue'

const props = defineProps<{ symbol: string }>()
const loading = ref(true)
const bars = ref<Record<string, unknown>[]>([])
const barFreq = ref<'1d' | '5m'>('1d')
const advice = ref<Record<string, unknown>[]>([])
const fund = ref<Record<string, unknown> | null>(null)
const mediaItems = ref<MediaItem[]>([])
const mediaNews = ref<MediaItem[]>([])
const mediaReports = ref<MediaItem[]>([])
const mediaLoading = ref(false)
const orderBook = ref<OrderBook | null>(null)
const orderBookLoading = ref(false)
const orderBookPolling = ref(false)
const ORDER_BOOK_POLL_MS = 3000
let orderBookPollTimer: ReturnType<typeof setInterval> | null = null
const tickFeed = ref<TickFeed | null>(null)
const tickLoading = ref(false)
const tickPolling = ref(false)
const tickEmptyHint = ref('暂无分笔数据')
const TICK_POLL_MS = 3000
let tickPollTimer: ReturnType<typeof setInterval> | null = null

const symbolDecoded = computed(() => decodeURIComponent(props.symbol))

const fundSummary = computed(() => {
  const s = fund.value?.summary
  if (!Array.isArray(s)) return []
  return s as { label: string; value: string }[]
})

function fmtNum(v: unknown): string {
  if (v === null || v === undefined || v === '') return '-'
  const n = Number(v)
  return Number.isFinite(n) ? String(n) : '-'
}

async function loadBars() {
  const sym = symbolDecoded.value
  const limit = barFreq.value === '5m' ? 240 : 120
  try {
    const { data: ind } = await api.get('/api/indicators', {
      params: { symbol: sym, limit, freq: barFreq.value },
    })
    bars.value = ind.data || []
    if (!bars.value.length) {
      const { data: barRes } = await api.get('/api/bars', {
        params: { symbol: sym, limit, freq: barFreq.value },
      })
      bars.value = barRes.data || []
    }
  } catch {
    bars.value = []
  }
}

async function loadFundamental() {
  const sym = symbolDecoded.value
  try {
    const { data: f } = await api.get('/api/fundamental', { params: { symbol: sym } })
    fund.value = f
  } catch {
    fund.value = null
  }
}

async function loadAdvice() {
  const sym = symbolDecoded.value
  try {
    const { data: adv } = await api.get('/api/advice', { params: { symbol: sym, limit: 5 } })
    advice.value = adv.data || []
  } catch {
    advice.value = []
  }
}

async function loadOrderBook(silent = true) {
  const sym = symbolDecoded.value
  if (!silent) orderBookLoading.value = true
  try {
    const { data } = await api.get('/api/order-book', { params: { symbol: sym } })
    orderBook.value = data as OrderBook
  } catch {
    if (!silent) orderBook.value = null
  }
  if (!silent) orderBookLoading.value = false
}

function startOrderBookPoll() {
  stopOrderBookPoll()
  orderBookPolling.value = true
  orderBookPollTimer = setInterval(() => loadOrderBook(true), ORDER_BOOK_POLL_MS)
}

function stopOrderBookPoll() {
  orderBookPolling.value = false
  if (orderBookPollTimer) {
    clearInterval(orderBookPollTimer)
    orderBookPollTimer = null
  }
}

async function loadTicks(silent = true) {
  const sym = symbolDecoded.value
  if (!silent) tickLoading.value = true
  try {
    const { data } = await api.get('/api/ticks', { params: { symbol: sym, limit: 200 } })
    tickFeed.value = data as TickFeed
    if (tickFeed.value.in_session) {
      startTickPoll()
    } else {
      stopTickPoll()
      tickEmptyHint.value = tickFeed.value.date
        ? `非交易时段，展示 ${tickFeed.value.date} 收盘前分笔`
        : '暂无分笔数据'
    }
  } catch {
    if (!silent) tickFeed.value = null
    stopTickPoll()
  }
  if (!silent) tickLoading.value = false
}

function startTickPoll() {
  if (tickPollTimer) return
  tickPolling.value = true
  tickPollTimer = setInterval(() => loadTicks(true), TICK_POLL_MS)
}

function stopTickPoll() {
  tickPolling.value = false
  if (tickPollTimer) {
    clearInterval(tickPollTimer)
    tickPollTimer = null
  }
}

async function loadMedia() {
  const sym = symbolDecoded.value
  mediaLoading.value = true
  try {
    const { data } = await api.get('/api/media', {
      params: { symbol: sym, news_limit: 20, report_limit: 20 },
    })
    mediaNews.value = (data.news || []) as MediaItem[]
    mediaReports.value = (data.reports || []) as MediaItem[]
    mediaItems.value = (data.items || []) as MediaItem[]
  } catch {
    mediaNews.value = []
    mediaReports.value = []
    mediaItems.value = []
  }
  mediaLoading.value = false
}

async function load() {
  loading.value = true
  await Promise.all([
    loadBars(),
    loadAdvice(),
    loadFundamental(),
    loadMedia(),
    loadOrderBook(),
    loadTicks(),
  ])
  loading.value = false
}

async function genAdvice() {
  const sym = symbolDecoded.value
  await api.post('/api/advice/generate', null, { params: { symbol: sym } })
  await loadAdvice()
}

watch(() => props.symbol, async () => {
  stopOrderBookPoll()
  stopTickPoll()
  await load()
  startOrderBookPoll()
})

onMounted(async () => {
  await load()
  startOrderBookPoll()
})

onUnmounted(() => {
  stopOrderBookPoll()
  stopTickPoll()
})
</script>

<style scoped>
.stock-page {
  max-width: 1400px;
  margin: 0 auto;
}
.chart-row {
  margin-bottom: 16px;
}
.chart-card {
  margin-bottom: 16px;
}
@media (min-width: 1200px) {
  .chart-card {
    margin-bottom: 0;
  }
}
.card-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.info-row {
  margin-bottom: 16px;
}
.side-card {
  min-height: 280px;
  margin-bottom: 16px;
}
.fund-metrics {
  margin-bottom: 8px;
}
.fund-collapse {
  margin-top: 8px;
  border: none;
}
.fund-source {
  margin-top: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.advice-list {
  max-height: 360px;
  overflow-y: auto;
}
@media (min-width: 1200px) {
  .side-card {
    margin-bottom: 0;
  }
}
</style>
