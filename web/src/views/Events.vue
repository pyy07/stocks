<template>
  <div>
    <PageHeader title="事件轴" subtitle="实时行情、新闻与建议事件（WebSocket）" />
    <el-card class="page-card" shadow="never">
    <template #header>事件时间轴</template>
    <el-timeline>
      <el-timeline-item v-for="e in events" :key="e.id" :timestamp="String(e.ts)">
        <el-tag size="small">{{ e.event_type }}</el-tag>
        {{ e.symbol }}
        <pre class="payload">{{ JSON.stringify(e.payload, null, 2) }}</pre>
      </el-timeline-item>
    </el-timeline>
  </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { api, wsEvents } from '../api/client'
import PageHeader from '../components/PageHeader.vue'

const events = ref<Record<string, unknown>[]>([])
let ws: WebSocket | null = null

onMounted(async () => {
  const { data } = await api.get('/api/events', { params: { limit: 30 } })
  events.value = data.data || []
  ws = wsEvents((msg) => {
    const m = msg as Record<string, unknown>
    events.value.unshift({
      id: m.id,
      event_type: m.event_type,
      symbol: m.symbol,
      payload: m.payload,
      ts: m.ts,
    })
    if (events.value.length > 100) events.value.pop()
  })
})

onUnmounted(() => ws?.close())
</script>

<style scoped>
.payload { font-size: 11px; max-height: 120px; overflow: auto; }
</style>
