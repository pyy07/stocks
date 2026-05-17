import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'
import DataExplorer from '../views/DataExplorer.vue'
import Stock from '../views/Stock.vue'
import Events from '../views/Events.vue'
import Strategies from '../views/Strategies.vue'
import Backtest from '../views/Backtest.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Dashboard },
    { path: '/data', component: DataExplorer },
    { path: '/stock/:symbol', component: Stock, props: true },
    { path: '/events', component: Events },
    { path: '/strategies', component: Strategies },
    { path: '/backtest/:id', component: Backtest, props: true },
  ],
})

export default router
