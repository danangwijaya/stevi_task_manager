import axios from 'axios'

// Dynamically determine backend URL
const getBaseUrl = () => {
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL
  }
  // In development, connect directly to FastAPI port 8000 to bypass proxy issues
  if (typeof window !== 'undefined' && (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')) {
    return `http://${window.location.hostname}:8000/api/v1`
  }
  return '/api/v1'
}

const api = axios.create({
  baseURL: getBaseUrl(),
  timeout: 120000 // 120s default timeout for large spatial datasets
})

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('geoai_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('geoai_token')
      localStorage.removeItem('geoai_user')
      const publicPaths = ['/', '/login', '/landscape', '/analisis']
      const currentPath = typeof window !== 'undefined' ? window.location.pathname : ''
      const isPublic = publicPaths.includes(currentPath) || currentPath.startsWith('/project') || currentPath.startsWith('/analisis')
      if (!isPublic && typeof window !== 'undefined') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export { api }

export default {
  // Generic HTTP methods
  get: (url, config) => api.get(url, config),
  post: (url, data, config) => api.post(url, data, config),
  put: (url, data, config) => api.put(url, data, config),
  delete: (url, config) => api.delete(url, config),

  // ArcGIS Token
  getArcgisToken: () => api.get('/arcgis/token'),

  // Auth
  login: (credentials) => api.post('/auth/login', credentials),
  signup: (userData) => api.post('/auth/signup', userData),
  oauthLogin: (oauthData) => api.post('/auth/oauth', oauthData),
  getMe: () => api.get('/auth/me'),
  updateMe: (profileData) => api.put('/auth/me', profileData),
  getUsers: () => api.get('/auth/users'),
  createUser: (userData) => api.post('/auth/users', userData),
  updateUser: (userId, userData) => api.put(`/auth/users/${userId}`, userData),
  deleteUser: (userId) => api.delete(`/auth/users/${userId}`),
  resetPassword: (userId, data) => api.post(`/auth/users/${userId}/reset-password`, data),

  // Projects & Tasks
  getProjects: () => api.get('/tasks/projects'),
  createProject: (projectData) => api.post('/tasks/projects', projectData),
  updateProject: (projectId, projectData) => api.put(`/tasks/projects/${projectId}`, projectData),
  deleteProject: (projectId) => api.delete(`/tasks/projects/${projectId}`),
  resetProjectProgress: (projectId) => api.post(`/tasks/projects/${projectId}/reset`),
  getTasks: (params) => api.get('/tasks/', { params }),
  getTaskDetail: (taskId) => api.get(`/tasks/${taskId}`),
  getTaskSiblings: (taskId) => api.get(`/tasks/${taskId}/siblings`),
  createTask: (taskData) => api.post('/tasks/', taskData),
  assignTask: (taskId, userId) => api.post(`/tasks/${taskId}/assign`, { user_id: userId }),
  claimTask: (taskId) => api.post(`/tasks/${taskId}/claim`),
  unclaimTask: (taskId) => api.post(`/tasks/${taskId}/unclaim`),
  resetTaskAnnotations: (taskId) => api.post(`/tasks/${taskId}/reset-annotations`),
  updateTaskStatus: (taskId, status, reviewerNotes = null) => 
    api.post(`/tasks/${taskId}/status`, { status, reviewer_notes: reviewerNotes }),
  getStatsSummary: () => api.get('/tasks/stats/summary'),

  // Task Review Pins / Notes
  getTaskReviewPins: (taskId) => api.get(`/tasks/${taskId}/review-pins`),
  createTaskReviewPin: (taskId, data) => api.post(`/tasks/${taskId}/review-pins`, data),
  updateTaskReviewPin: (taskId, pinId, data) => api.patch(`/tasks/${taskId}/review-pins/${pinId}`, data),
  deleteTaskReviewPin: (taskId, pinId) => api.delete(`/tasks/${taskId}/review-pins/${pinId}`),

  // Annotations & Classes
  getClasses: () => api.get('/annotations/classes'),
  getAnnotationsOverview: (params) => api.get('/annotations/overview', { params }),
  getAllAnnotationsFeatures: (params) => api.get('/annotations/all-features', { params }),
  getGridAnnotations: (taskGridId, params = {}) => api.get(`/annotations/grid/${taskGridId}`, { params }),
  // Offline round trip (QGIS/ArcGIS): SHP + clipped Sentinel-2 COG per grid, SHP import (preview, then overwrite)
  downloadGridShp: (taskGridId) => api.get(`/annotations/grid/${taskGridId}/export/shp`, { responseType: 'blob', timeout: 120000 }),
  downloadGridRaster: (taskGridId, year) => api.get(`/annotations/grid/${taskGridId}/export/raster`, { params: { year }, responseType: 'blob', timeout: 180000 }),
  importGridShp: (taskGridId, file, dryRun, allowOtherYear = false) => {
    const form = new FormData()
    form.append('file', file)
    return api.post(`/annotations/grid/${taskGridId}/import/shp`, form, {
      params: { dry_run: dryRun, allow_other_year: allowOtherYear },
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 180000
    })
  },
  getNeighborAnnotations: (taskGridId) => api.get(`/annotations/grid/${taskGridId}/neighbors-features`),
  // Delta save: only changed polygons and named deletes (see services/deltaSave.js)
  saveGridChanges: (taskGridId, payload) =>
    api.post(`/annotations/grid/${taskGridId}/changes`, payload, { timeout: 180000 }),
  saveGridAnnotations: (taskGridId, features, syncedAt = null, ctx = undefined) => api.post(`/annotations/grid/${taskGridId}`, {
    task_grid_id: taskGridId,
    synced_at: syncedAt,
    features: features,
    ctx: ctx
  }, { timeout: 180000 }), // 3 minutes timeout for massive multi-thousand polygon grids
  deleteAnnotation: (annId) => api.delete(`/annotations/${annId}`),
  initBasePolygon: (taskGridId) => api.post(`/annotations/grid/${taskGridId}/init-base`),
  validateTopology: (taskGridId) => api.post(`/annotations/grid/${taskGridId}/validate-topology`),
  autoHealTopology: (taskGridId, options = null) => api.post(`/annotations/grid/${taskGridId}/auto-heal-topology`, options || {}),
  resolveOverlap: (payload) => api.post('/annotations/resolve-overlap', payload),
  repairAnnotationGeometry: (annId) => api.post(`/annotations/${annId}/repair-geometry`),
  fillGridGaps: (taskGridId, classId = 0, minArea = 1.0) =>
    api.post(`/annotations/grid/${taskGridId}/fill-gaps`, { class_id: classId, min_gap_area_sqm: minArea }),
  copyAnnotations: (targetId, sourceId) => api.post(`/annotations/grid/${targetId}/copy-from/${sourceId}`),
  splitByPolygon: (taskGridId, cuttingGeom, targetAnnId = null, newClassId = 0, targetFeature = null, persist = false) =>
    api.post('/annotations/split-by-polygon', {
      task_grid_id: taskGridId,
      cutting_geom: cuttingGeom,
      target_annotation_id: targetAnnId,
      target_feature: targetFeature,
      new_class_id: newClassId,
      persist: persist
    }),
  // Which interior rings of a polygon are empty vs occupied by other polygons (server-side, indexed)
  holeOccupancy: (taskGridId, geometry, excludeAnnotationId = null) =>
    api.post('/annotations/hole-occupancy', {
      task_grid_id: taskGridId,
      geometry,
      exclude_annotation_id: excludeAnnotationId
    }),
  splitByLine: (taskGridId, lineGeom, targetAnnId = null, newClassId = 0, targetFeature = null, persist = false) =>
    api.post('/annotations/split-by-line', {
      task_grid_id: taskGridId,
      line_geom: lineGeom,
      target_annotation_id: targetAnnId,
      target_feature: targetFeature,
      new_class_id: newClassId,
      persist: persist
    }),
  mergePolygons: (taskGridId, annotationIds = [], targetClassId = 0, features = null, persist = false) =>
    api.post('/annotations/merge', {
      task_grid_id: taskGridId,
      annotation_ids: annotationIds,
      target_class_id: targetClassId,
      features: features,
      persist: persist
    }),
  smartDeletePolygon: (taskGridId, annotationId, absorbIntoId = null) =>
    api.post(`/annotations/grid/${taskGridId}/smart-delete`, {
      annotation_id: annotationId,
      absorb_into_id: absorbIntoId
    }),
  updateAnnotationClass: (annId, classId) =>
    api.put(`/annotations/${annId}/class`, { class_id: classId }),

  // Version Snapshots & Audit Logs
  getGridSnapshots: (taskGridId) => api.get(`/annotations/grid/${taskGridId}/snapshots`),
  getGridSnapshotDetail: (taskGridId, snapshotId) => api.get(`/annotations/grid/${taskGridId}/snapshots/${snapshotId}`),
  restoreGridSnapshot: (taskGridId, snapshotId) => api.post(`/annotations/grid/${taskGridId}/snapshots/${snapshotId}/restore`),
  getAuditLogs: (params = {}) => api.get('/annotations/audit-logs', { params }),

  // GEE Satellite Layers
  getGEEStatus: () => api.get('/gee/status'),
  getGEETiles: (params) => api.get('/gee/tiles', { params }),

  // 1-Click Export & Vector Export
  triggerExport: (year = 2025, onlyApproved = false, studyAreaId = null) => 
    api.post('/export/trigger', null, { params: { year, only_approved: onlyApproved, study_area_id: studyAreaId } }),
  getDownloadUrl: (jobId) => `${getBaseUrl()}/export/download/${jobId}`,
  
  // Vector Training Samples Export (GeoJSON & Shapefile)
  getVectorExportSummary: (params = {}) => api.get('/export/vector/summary', { params }),
  getVectorGeoJsonDownloadUrl: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return `${getBaseUrl()}/export/vector/geojson${qs ? '?' + qs : ''}`
  },
  getVectorShapefileDownloadUrl: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return `${getBaseUrl()}/export/vector/shapefile${qs ? '?' + qs : ''}`
  },
  downloadVectorGeoJson: (params = {}) =>
    api.get('/export/vector/geojson', { params, responseType: 'blob', timeout: 300000 }),
  downloadVectorShapefile: (params = {}) =>
    api.get('/export/vector/shapefile', { params, responseType: 'blob', timeout: 300000 }),

  // Import Custom Grid (Shapefile / GeoJSON)
  importGrid: (formData) => api.post('/tasks/import-grid', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),

  // Dynamic Sentinel-2 COG Raster Layer (2025, 2022, 2018+)
  getRasterYears: () => api.get('/raster/years'),
  getRasterPackages: () => api.get('/raster/packages'),
  uploadRasterZip: (formData) => api.post('/raster/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  getGridRasterInfo: (gridCode) => api.get(`/raster/info/${gridCode}`),
  getGridRasterTileUrl: (year, gridCode, mode = 'rgb', gamma = 1.0) =>
    `${getBaseUrl()}/raster/tiles/${year}/${gridCode}/{z}/{x}/{y}.png?mode=${mode}&gamma=${gamma}`,
  getMosaicRasterTileUrl: (year, mode = 'rgb', gamma = 1.0) =>
    `${getBaseUrl()}/raster/tiles/${year}/{z}/{x}/{y}.png?mode=${mode}&gamma=${gamma}`,

  // Progress Reports & Monitoring Table
  getProgressTable: (params = {}) => api.get('/reports/progress-table', { params }),
  updateTaskStage: (taskId, data) => api.patch(`/reports/tasks/${taskId}/stages`, data),
  downloadProgressExcel: (params = {}) => api.get('/reports/export/excel', { params, responseType: 'blob' }),
  downloadProgressCsv: (params = {}) => api.get('/reports/export/csv', { params, responseType: 'blob' }),

  // AI-Assisted Digitizing (Magic Wand)
  requestAISegment: (data) => api.post('/annotations/ai-segment', data),

  // Leaderboard & Productivity Analytics
  getMapperLeaderboard: (params = {}) => api.get('/tasks/analytics/leaderboard', { params }),

  // Tile Cache Management
  clearTileCache: () => api.post('/raster/clear-tile-cache'),

  // Generic axios helpers & baseURL for SDI/OGC modules
  defaults: api.defaults,
  getBaseUrl,
  get: (...args) => api.get(...args),
  post: (...args) => api.post(...args),
  put: (...args) => api.put(...args),
  patch: (...args) => api.patch(...args),
  delete: (...args) => api.delete(...args)
}
