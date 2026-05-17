<template>
  <el-card class="page-card media-card" shadow="never">
    <template #header>
      <div class="media-header">
        <span>消息面</span>
        <el-button size="small" :loading="loading" @click="emit('refresh')">刷新</el-button>
      </div>
    </template>

    <el-tabs v-model="activeTab" class="media-tabs">
      <el-tab-pane label="全部" name="all">
        <MediaList :items="items" empty-text="暂无新闻与研报" />
      </el-tab-pane>
      <el-tab-pane :label="`新闻 (${news.length})`" name="news">
        <MediaList :items="news" empty-text="暂无相关新闻" />
      </el-tab-pane>
      <el-tab-pane :label="`研报 (${reports.length})`" name="report">
        <MediaList :items="reports" empty-text="暂无个股研报" />
      </el-tab-pane>
    </el-tabs>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import MediaList, { type MediaItem } from './MediaList.vue'

defineProps<{
  items: MediaItem[]
  news: MediaItem[]
  reports: MediaItem[]
  loading?: boolean
}>()

const emit = defineEmits<{ refresh: [] }>()
const activeTab = ref('all')
</script>

<style scoped>
.media-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.media-tabs :deep(.el-tabs__content) {
  max-height: 420px;
  overflow-y: auto;
}
</style>
