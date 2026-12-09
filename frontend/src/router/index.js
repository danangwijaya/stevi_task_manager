import { createRouter, createWebHistory } from 'vue-router'
import LandingView from '../views/LandingView.vue'
import ProjectDetailView from '../views/ProjectDetailView.vue'
import DashboardView from '../views/DashboardView.vue'
import TaskingManagerView from '../views/TaskingManagerView.vue'
import AnnotatorMapView from '../views/AnnotatorMapView.vue'
import AdminQCView from '../views/AdminQCView.vue'
import AdminPanelView from '../views/AdminPanelView.vue'
import ExportDatasetView from '../views/ExportDatasetView.vue'
import ExploreProjectsView from '../views/ExploreProjectsView.vue'
import LoginView from '../views/LoginView.vue'
import LandscapeView from '../views/LandscapeView.vue'
import GeoSteviaAnalyticsView from '../views/GeoSteviaAnalyticsView.vue'
import AnalysisDashboardView from '../views/AnalysisDashboardView.vue'
import { versionState } from '../services/versionCheck'

const routes = [
  {
    path: '/',
    name: 'landing',
    component: LandingView
  },
  {
    path: '/projects',
    name: 'projects',
    component: ExploreProjectsView
  },
  {
    path: '/explore',
    redirect: '/projects'
  },
  {
    path: '/project/:id?',
    name: 'project-detail',
    component: ProjectDetailView
  },
  {
    path: '/login',
    name: 'login',
    component: LoginView
  },
  {
    path: '/dashboard',
    name: 'dashboard',
    component: DashboardView,
    meta: { requiresAuth: true }
  },
  {
    path: '/tasking',
    name: 'tasking',
    component: TaskingManagerView,
    meta: { requiresAuth: true }
  },
  {
    path: '/map',
    name: 'map',
    component: AnnotatorMapView,
    meta: { requiresAuth: true }
  },
  {
    path: '/qc',
    alias: ['/admin/qc', '/admin/review'],
    name: 'qc',
    component: AdminQCView,
    meta: { requiresAuth: true, requiresReviewer: true }
  },
  {
    path: '/admin',
    name: 'admin',
    component: AdminPanelView,
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/export',
    name: 'export',
    component: ExportDatasetView,
    meta: { requiresAuth: true }
  },
  {
    path: '/rekap',
    alias: ['/monitoring', '/rekap-monitoring'],
    redirect: '/admin?tab=rekap_monitoring'
  },
  {
    path: '/landscape',
    name: 'landscape',
    component: LandscapeView
  },
  {
    path: '/geostevia',
    alias: ['/analytics-demo'],
    name: 'geostevia-analytics',
    component: GeoSteviaAnalyticsView
  },
  {
    path: '/analisis/:jobId?',
    name: 'analysis-dashboard',
    component: AnalysisDashboardView
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  }
})

router.beforeEach((to, from, next) => {
  // A newer build is deployed: leave through a full page load so the next page runs the new code. The map's own
  // beforeunload prompt still protects unsaved work.
  if (versionState.newVersion && from.matched.length && to.fullPath !== from.fullPath) {
    window.location.assign(router.resolve(to).href)
    next(false)
    return
  }

  const token = localStorage.getItem('geoai_token')
  const userRaw = localStorage.getItem('geoai_user')

  if (to.meta.requiresAuth && !token) {
    next('/login')
    return
  }

  if (to.meta.requiresReviewer) {
    try {
      const user = userRaw ? JSON.parse(userRaw) : null
      const role = (user?.role || '').toLowerCase()
      if (!user || !['admin', 'dosen', 'supervisi'].includes(role)) {
        next('/dashboard')
        return
      }
    } catch {
      next('/dashboard')
      return
    }
  }

  if (to.meta.requiresAdmin) {
    try {
      const user = userRaw ? JSON.parse(userRaw) : null
      if (!user || (user.role || '').toLowerCase() !== 'admin') {
        next('/dashboard')
        return
      }
    } catch {
      next('/dashboard')
      return
    }
  }

  if (to.path === '/login' && token) {
    next('/')
  } else {
    next()
  }
})

export default router
