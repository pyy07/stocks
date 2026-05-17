<template>
  <el-card shadow="hover" class="advice-card">
    <template #header>
      <span>{{ advice.symbol }}</span>
      <el-tag :type="tagType" size="small">{{ ratingText }}</el-tag>
    </template>
    <p>置信度: {{ (advice.confidence * 100).toFixed(0) }}%</p>
    <ul>
      <li v-for="(r, i) in reasons" :key="i">{{ r }}</li>
    </ul>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ advice: Record<string, unknown> }>()

const ratingText = computed(() => {
  const m: Record<string, string> = { buy: '买入', hold: '观望', sell: '卖出' }
  return m[String(props.advice.rating)] || String(props.advice.rating)
})

const tagType = computed(() => {
  const r = props.advice.rating
  if (r === 'buy') return 'danger'
  if (r === 'sell') return 'success'
  return 'info'
})

const reasons = computed(() => {
  const r = props.advice.reasons
  return Array.isArray(r) ? r : []
})
</script>

<style scoped>
.advice-card { margin-bottom: 8px; }
ul { margin: 0; padding-left: 18px; font-size: 13px; }
</style>
