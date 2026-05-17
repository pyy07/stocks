<template>
  <div>
    <PageHeader title="策略回测" subtitle="加载 YAML 策略并查看历史回测结果" />
    <el-card class="page-card" shadow="never">
    <template #header>运行回测</template>
    <el-form :inline="true">
      <el-form-item label="策略">
        <el-select v-model="strategyPath" style="width:240px">
          <el-option v-for="s in strategies" :key="s.path" :label="s.name" :value="s.path" />
        </el-select>
      </el-form-item>
      <el-form-item label="股票">
        <el-input v-model="symbol" style="width:140px" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="running" @click="run">运行回测</el-button>
      </el-form-item>
    </el-form>
    <el-alert v-if="result" :title="`run_id: ${result.run_id}`" type="success" show-icon>
      <pre>{{ JSON.stringify(result.metrics, null, 2) }}</pre>
      <el-button size="small" @click="$router.push(`/backtest/${result.run_id}`)">查看报告</el-button>
    </el-alert>
  </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '../api/client'
import PageHeader from '../components/PageHeader.vue'

const strategies = ref<{ name: string; path: string }[]>([])
const strategyPath = ref('')
const symbol = ref('600519.SH')
const running = ref(false)
const result = ref<{ run_id: string; metrics: unknown } | null>(null)

onMounted(async () => {
  const { data } = await api.get('/api/strategies')
  strategies.value = data.data || []
  if (strategies.value.length) strategyPath.value = strategies.value[0].path
})

async function run() {
  running.value = true
  try {
    const end = new Date().toISOString().slice(0, 10)
    const start = new Date(Date.now() - 365 * 86400000).toISOString().slice(0, 10)
    const { data } = await api.post('/api/backtest/run', {
      strategy_path: strategyPath.value,
      symbol: symbol.value,
      start,
      end,
    })
    result.value = data
  } finally {
    running.value = false
  }
}
</script>
