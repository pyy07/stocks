<template>
  <el-container class="layout-root">
    <el-aside width="220px" class="sidebar">
      <div class="logo">
        <el-icon :size="22"><TrendCharts /></el-icon>
        <span>Stocks</span>
      </div>
      <el-menu router :default-active="route.path">
        <el-menu-item index="/">
          <el-icon><Odometer /></el-icon>
          <span>仪表盘</span>
        </el-menu-item>
        <el-menu-item index="/data">
          <el-icon><Coin /></el-icon>
          <span>数据浏览</span>
        </el-menu-item>
        <el-menu-item index="/events">
          <el-icon><Bell /></el-icon>
          <span>事件轴</span>
        </el-menu-item>
        <el-menu-item index="/strategies">
          <el-icon><DataLine /></el-icon>
          <span>策略回测</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="app-header">
        <div class="header-left">
          <span class="title">A股投研分析平台</span>
          <el-tag :type="monitor ? 'success' : 'info'" effect="light" round size="small">
            监控 {{ monitor ? '运行中' : '已停止' }}
          </el-tag>
        </div>
        <div class="header-actions">
          <el-button :type="monitor ? 'warning' : 'primary'" size="small" @click="toggleMonitor">
            {{ monitor ? '停止监控' : '启动监控' }}
          </el-button>
          <el-button size="small" :loading="syncing" @click="syncData">同步数据</el-button>
        </div>
      </el-header>
      <el-main class="app-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Bell, Coin, DataLine, Odometer, TrendCharts } from '@element-plus/icons-vue'
import { api } from './api/client'

const route = useRoute()
const monitor = ref(false)
const syncing = ref(false)

async function refreshStatus() {
  const { data } = await api.get('/api/monitor/status')
  monitor.value = data.running
}

async function toggleMonitor() {
  if (monitor.value) await api.post('/api/monitor/stop')
  else await api.post('/api/monitor/start')
  await refreshStatus()
  ElMessage.success(monitor.value ? '监控已启动' : '监控已停止')
}

async function syncData() {
  syncing.value = true
  try {
    const { data } = await api.post('/api/sync', null, { params: { freq: '1d', days: 365 } })
    const { data: d5 } = await api.post('/api/sync', null, { params: { freq: '5m', days: 10 } })
    ElMessage.success(
      `同步完成：日线 ${data.bars_rows} 行，5分钟 ${d5.bars_rows} 行（股票池 ${data.securities}）`
    )
  } catch {
    ElMessage.error('同步失败')
  } finally {
    syncing.value = false
  }
}

onMounted(refreshStatus)
</script>

<style scoped>
.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.title {
  font-weight: 600;
  font-size: 16px;
  color: #0f172a;
}
.header-actions {
  display: flex;
  gap: 8px;
}
</style>
