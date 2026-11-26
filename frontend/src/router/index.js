/**
 * Vue Router configuration.
 * Defines all application routes with lazy loading for performance.
 */
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { title: 'Dashboard | Solar Site Analyzer' }
  },
  {
    path: '/map',
    name: 'Map',
    component: () => import('@/views/MapView.vue'),
    meta: { title: 'Interactive Map | Solar Site Analyzer' }
  },
  {
    path: '/sites',
    name: 'Sites',
    component: () => import('@/views/SitesView.vue'),
    meta: { title: 'All Sites | Solar Site Analyzer' }
  },
  {
    path: '/sites/:id',
    name: 'SiteDetail',
    component: () => import('@/views/SiteDetailView.vue'),
    meta: { title: 'Site Details | Solar Site Analyzer' }
  },
  {
    path: '/analyze',
    name: 'Analyze',
    component: () => import('@/views/AnalyzeView.vue'),
    meta: { title: 'Custom Analysis | Solar Site Analyzer' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

// Update document title on navigation
router.afterEach((to) => {
  document.title = to.meta.title || 'Solar Site Analyzer'
})

export default router
