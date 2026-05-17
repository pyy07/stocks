<template>
  <el-empty v-if="!items.length" :description="emptyText" />
  <ul v-else class="media-list">
    <li v-for="(item, idx) in items" :key="idx" class="media-item">
      <div class="media-item-head">
        <el-tag size="small" :type="item.item_type === 'report' ? 'warning' : 'info'">
          {{ item.item_type === 'report' ? '研报' : '新闻' }}
        </el-tag>
        <el-tag v-if="item.rating" size="small" type="success" style="margin-left: 6px">
          {{ item.rating }}
        </el-tag>
        <span class="media-time">{{ item.published_at || '' }}</span>
      </div>
      <el-link v-if="item.url" :href="item.url" target="_blank" type="primary" :underline="false">
        {{ item.title || '查看详情' }}
      </el-link>
      <span v-else class="media-title">{{ item.title }}</span>
      <div v-if="item.source" class="media-meta">{{ item.source }}</div>
      <div v-if="item.summary" class="media-summary">{{ item.summary }}</div>
    </li>
  </ul>
</template>

<script setup lang="ts">
export interface MediaItem {
  item_type?: string
  title?: string
  url?: string
  published_at?: string
  source?: string
  rating?: string
  summary?: string
}

defineProps<{
  items: MediaItem[]
  emptyText?: string
}>()
</script>

<style scoped>
.media-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.media-item {
  padding: 12px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.media-item:last-child {
  border-bottom: none;
}
.media-item-head {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}
.media-time {
  margin-left: auto;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.media-title {
  font-size: 14px;
  font-weight: 500;
}
.media-meta {
  margin-top: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.media-summary {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-regular);
}
</style>
