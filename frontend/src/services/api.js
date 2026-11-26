/**
 * Axios API client configured to call the FastAPI backend.
 * Handles base URL, default headers, and global error handling.
 */
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',         // Proxied to http://localhost:8000/api via vite.config.js
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json'
  }
})

// Request interceptor — could add auth headers here in production
api.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error)
)

// Response interceptor — normalize error messages
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected error occurred'
    console.error(`API Error [${error.response?.status}]:`, message)
    return Promise.reject({ status: error.response?.status, message })
  }
)

// ─────────────────────────── API Functions ───────────────────────────────

/**
 * Fetch all sites with optional filters.
 * @param {Object} params - Query parameters (min_score, max_score, limit, offset, etc.)
 */
export const getSites = (params = {}) =>
  api.get('/sites', { params })

/**
 * Fetch detailed information for a single site.
 * @param {number} id - Site ID
 */
export const getSiteById = (id) =>
  api.get(`/sites/${id}`)

/**
 * Trigger score recalculation with custom weights.
 * @param {Object} weights - { solar, area, grid, slope, infrastructure } (must sum to 1.0)
 */
export const runAnalysis = (weights) =>
  api.post('/analyze', { weights })

/**
 * Fetch aggregate statistics across all sites.
 */
export const getStatistics = () =>
  api.get('/statistics')

/**
 * Export site data.
 * @param {string} format - 'csv' or 'json'
 * @param {number|null} minScore - Minimum score filter
 */
export const exportData = (format = 'csv', minScore = null) => {
  const params = { format }
  if (minScore !== null) params.min_score = minScore
  return api.get('/export', {
    params,
    responseType: format === 'csv' ? 'blob' : 'json'
  })
}

/**
 * Upload a CSV or GeoJSON/JSON spatial dataset to the backend.
 * @param {File} file
 */
export const uploadDataset = (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/sites/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export default api
