/**
 * Pinia store for solar sites state management.
 * Preserves all existing API contracts while adding toast notifications,
 * score delta tracking, and client-side extended spatial filtering.
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getSites, getSiteById, runAnalysis, getStatistics, exportData, uploadDataset } from '@/services/api'

export const useSitesStore = defineStore('sites', () => {
  // ──────────────────────── State ─────────────────────────
  const sites = ref([])
  const allSitesCache = ref([]) // Full dataset for client-side filtering & stats
  const selectedSite = ref(null)
  const statistics = ref(null)
  const loading = ref(false)
  const analyzing = ref(false)
  const error = ref(null)
  const totalSites = ref(0)

  // Track previous scores before recalculation to compute score deltas
  const previousScores = ref({})
  const scoreDeltas = ref({})

  // Toast notification queue
  const toasts = ref([])
  let toastSeq = 0

  // Filter state
  const filters = ref({
    search: '',
    minScore: null,
    maxScore: null,
    landType: '',
    region: '',
    minIrradiance: null,
    minArea: null,
    maxGridDistance: null,
    maxSlope: null,
    sortBy: 'total_suitability_score',
    sortOrder: 'desc',
    limit: 50,
    offset: 0,
  })

  // Custom weights for analysis
  const weights = ref({
    solar: 0.35,
    area: 0.25,
    grid: 0.20,
    slope: 0.15,
    infrastructure: 0.05,
  })

  // ──────────────────────── Helpers ───────────────────────
  function addToast({ title, message = '', type = 'info', duration = 4000 }) {
    const id = ++toastSeq
    toasts.value.push({ id, title, message, type })
    if (duration > 0) {
      setTimeout(() => removeToast(id), duration)
    }
    return id
  }

  function removeToast(id) {
    toasts.value = toasts.value.filter(t => t.id !== id)
  }

  // ──────────────────────── Getters ───────────────────────
  const topSites = computed(() =>
    [...allSitesCache.value]
      .filter(s => s.total_suitability_score !== null)
      .sort((a, b) => (b.total_suitability_score || 0) - (a.total_suitability_score || 0))
      .slice(0, 10)
  )

  const landTypes = computed(() => {
    const source = allSitesCache.value.length ? allSitesCache.value : sites.value
    const types = new Set(source.map(s => s.land_type).filter(Boolean))
    return Array.from(types).sort()
  })

  const filteredSites = computed(() => {
    let list = [...sites.value]

    if (filters.value.search) {
      const q = filters.value.search.toLowerCase().trim()
      list = list.filter(s =>
        s.site_name?.toLowerCase().includes(q) ||
        s.land_type?.toLowerCase().includes(q) ||
        s.region?.toLowerCase().includes(q)
      )
    }
    if (filters.value.minIrradiance !== null && filters.value.minIrradiance !== '') {
      list = list.filter(s => s.solar_irradiance_kwh >= Number(filters.value.minIrradiance))
    }
    if (filters.value.minArea !== null && filters.value.minArea !== '') {
      list = list.filter(s => s.area_sqm >= Number(filters.value.minArea))
    }
    if (filters.value.maxGridDistance !== null && filters.value.maxGridDistance !== '') {
      list = list.filter(s => s.grid_distance_km <= Number(filters.value.maxGridDistance))
    }
    if (filters.value.maxSlope !== null && filters.value.maxSlope !== '') {
      list = list.filter(s => s.slope_degrees <= Number(filters.value.maxSlope))
    }

    // Client-side sort for fields not natively sorted by backend (e.g. grid_distance_km)
    if (filters.value.sortBy === 'grid_distance_km') {
      const dir = filters.value.sortOrder === 'asc' ? 1 : -1
      list.sort((a, b) => (a.grid_distance_km - b.grid_distance_km) * dir)
    }

    return list
  })

  const weightsSum = computed(() =>
    Object.values(weights.value).reduce((sum, w) => sum + Number(w || 0), 0)
  )

  const weightsValid = computed(() =>
    Math.abs(weightsSum.value - 1.0) < 0.001
  )

  // ──────────────────────── Actions ───────────────────────
  async function fetchSites() {
    loading.value = true
    error.value = null
    try {
      const params = {}
      if (filters.value.minScore !== null && filters.value.minScore !== '') params.min_score = filters.value.minScore
      if (filters.value.maxScore !== null && filters.value.maxScore !== '') params.max_score = filters.value.maxScore
      if (filters.value.landType) params.land_type = filters.value.landType
      if (filters.value.region) params.region = filters.value.region
      // Backend supports total_suitability_score, area_sqm, solar_irradiance_kwh, site_name
      const backendSort = ['total_suitability_score', 'area_sqm', 'solar_irradiance_kwh', 'site_name'].includes(filters.value.sortBy)
        ? filters.value.sortBy
        : 'total_suitability_score'
      params.sort_by = backendSort
      params.sort_order = filters.value.sortOrder
      params.limit = filters.value.limit
      params.offset = filters.value.offset

      const { data } = await getSites(params)
      sites.value = data.items
      totalSites.value = data.total

      // Update full cache if unfiltered
      if (!params.min_score && !params.max_score && !params.land_type && !params.region && params.limit >= 50) {
        allSitesCache.value = data.items
      } else if (!allSitesCache.value.length) {
        const fullRes = await getSites({ limit: 200 })
        allSitesCache.value = fullRes.data.items
      }
    } catch (err) {
      error.value = err.message || 'Failed to fetch sites'
      addToast({ title: 'Error loading sites', message: error.value, type: 'error' })
    } finally {
      loading.value = false
    }
  }

  async function fetchSiteById(id) {
    loading.value = true
    error.value = null
    try {
      const { data } = await getSiteById(id)
      selectedSite.value = data
      return data
    } catch (err) {
      error.value = err.message || `Failed to fetch site ${id}`
      addToast({ title: 'Error loading site', message: error.value, type: 'error' })
      return null
    } finally {
      loading.value = false
    }
  }

  async function triggerAnalysis() {
    if (!weightsValid.value) {
      error.value = `Weights must sum to 100% (current: ${(weightsSum.value * 100).toFixed(1)}%)`
      addToast({ title: 'Invalid Weights', message: error.value, type: 'error' })
      return null
    }

    // Snapshot current scores before running analysis
    const prevMap = {}
    const source = allSitesCache.value.length ? allSitesCache.value : sites.value
    source.forEach(s => {
      if (s.total_suitability_score !== null) {
        prevMap[s.site_id] = s.total_suitability_score
      }
    })
    previousScores.value = prevMap

    analyzing.value = true
    error.value = null
    try {
      const { data } = await runAnalysis(weights.value)
      await Promise.all([fetchSites(), fetchStatistics()])

      // Compute score deltas
      const deltas = {}
      allSitesCache.value.forEach(s => {
        if (prevMap[s.site_id] !== undefined && s.total_suitability_score !== null) {
          deltas[s.site_id] = Number((s.total_suitability_score - prevMap[s.site_id]).toFixed(2))
        }
      })
      scoreDeltas.value = deltas

      addToast({
        title: 'Analysis Complete',
        message: `Recalculated scores for ${data.sites_updated} sites.`,
        type: 'success',
      })
      return data
    } catch (err) {
      error.value = err.message || 'Analysis failed'
      addToast({ title: 'Analysis Failed', message: error.value, type: 'error' })
      return null
    } finally {
      analyzing.value = false
    }
  }

  async function fetchStatistics() {
    try {
      const { data } = await getStatistics()
      statistics.value = data
    } catch (err) {
      console.error('Failed to fetch statistics:', err)
    }
  }

  async function downloadExport(format = 'csv', minScore = null) {
    try {
      const { data, headers } = await exportData(format, minScore)
      const contentDisposition = headers['content-disposition'] || ''
      const filenameMatch = contentDisposition.match(/filename=(.+)/)
      const filename = filenameMatch ? filenameMatch[1] : `solar_sites.${format}`

      const blob =
        format === 'csv'
          ? new Blob([data], { type: 'text/csv' })
          : new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = filename
      link.click()
      URL.revokeObjectURL(url)
      addToast({
        title: `Exported ${format.toUpperCase()}`,
        message: `Downloaded ${filename}`,
        type: 'success',
      })
    } catch (err) {
      error.value = err.message || 'Export failed'
      addToast({ title: 'Export Failed', message: error.value, type: 'error' })
    }
  }

  async function uploadDatasetFile(file) {
    loading.value = true
    error.value = null
    try {
      const { data } = await uploadDataset(file)
      await Promise.all([fetchSites(), fetchStatistics()])
      addToast({
        title: 'Dataset Uploaded',
        message: data.message,
        type: 'success',
      })
      return data
    } catch (err) {
      error.value = err.message || 'Dataset upload failed'
      addToast({ title: 'Upload Failed', message: error.value, type: 'error' })
      return null
    } finally {
      loading.value = false
    }
  }

  function resetFilters() {
    filters.value = {
      search: '',
      minScore: null,
      maxScore: null,
      landType: '',
      region: '',
      minIrradiance: null,
      minArea: null,
      maxGridDistance: null,
      maxSlope: null,
      sortBy: 'total_suitability_score',
      sortOrder: 'desc',
      limit: 50,
      offset: 0,
    }
    fetchSites()
  }

  function resetWeights() {
    weights.value = { solar: 0.35, area: 0.25, grid: 0.20, slope: 0.15, infrastructure: 0.05 }
  }

  return {
    // State
    sites, allSitesCache, selectedSite, statistics, loading, analyzing, error,
    totalSites, filters, weights, toasts, previousScores, scoreDeltas,
    // Getters
    topSites, landTypes, filteredSites, weightsSum, weightsValid,
    // Actions
    addToast, removeToast,
    fetchSites, fetchSiteById, triggerAnalysis,
    fetchStatistics, downloadExport, uploadDatasetFile, resetFilters, resetWeights,
  }
})
