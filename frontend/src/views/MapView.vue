<template>
  <div class="map-page">
    <!-- Mobile Filter Toggle -->
    <div class="mobile-filter-bar">
      <button class="btn btn-secondary btn-sm" @click="mobileFiltersOpen = !mobileFiltersOpen">
        <SlidersHorizontal :size="15" />
        <span>{{ mobileFiltersOpen ? 'Hide Filters' : 'Filters & Sites' }}</span>
        <span class="count-pill">{{ store.filteredSites.length }}</span>
      </button>
      <button class="btn btn-ghost btn-sm" @click="mapRef?.fitAllSites()">
        <Maximize2 :size="14" />
        <span>Fit All</span>
      </button>
    </div>

    <!-- Left Filter & Site List Panel -->
    <aside :class="['map-sidebar', { 'mobile-open': mobileFiltersOpen }]">
      <div class="sidebar-top">
        <div class="sidebar-title-row">
          <div class="title-with-icon">
            <Filter :size="16" class="icon-accent" />
            <h2 class="sidebar-title">Spatial Filters</h2>
          </div>
          <span class="count-badge">{{ store.filteredSites.length }} sites</span>
        </div>

        <!-- Filters Form -->
        <div class="filters-grid">
          <div class="form-group col-2">
            <label class="form-label">Search Site</label>
            <input
              v-model="draft.search"
              type="text"
              class="form-input"
              placeholder="Site name..."
              @keyup.enter="applyFilters"
            />
          </div>

          <div class="form-group">
            <label class="form-label">Min Score</label>
            <input v-model.number="draft.minScore" type="number" class="form-input" placeholder="0" min="0" max="100" />
          </div>

          <div class="form-group">
            <label class="form-label">Max Score</label>
            <input v-model.number="draft.maxScore" type="number" class="form-input" placeholder="100" min="0" max="100" />
          </div>

          <div class="form-group col-2">
            <label class="form-label">Land Type</label>
            <select v-model="draft.landType" class="form-select">
              <option value="">All Land Types</option>
              <option v-for="type in store.landTypes" :key="type" :value="type">{{ type }}</option>
            </select>
          </div>

          <div class="form-group">
            <label class="form-label">Min Solar (kWh)</label>
            <input v-model.number="draft.minIrradiance" type="number" step="0.1" class="form-input" placeholder="e.g. 5.0" />
          </div>

          <div class="form-group">
            <label class="form-label">Min Area (m²)</label>
            <input v-model.number="draft.minArea" type="number" step="5000" class="form-input" placeholder="e.g. 30000" />
          </div>

          <div class="form-group">
            <label class="form-label">Max Grid (km)</label>
            <input v-model.number="draft.maxGridDistance" type="number" step="0.5" class="form-input" placeholder="e.g. 5" />
          </div>

          <div class="form-group">
            <label class="form-label">Max Slope (°)</label>
            <input v-model.number="draft.maxSlope" type="number" step="0.5" class="form-input" placeholder="e.g. 10" />
          </div>
        </div>

        <div class="filter-actions">
          <button class="btn btn-primary btn-sm" style="flex: 1;" @click="applyFilters">
            Apply Filters
          </button>
          <button class="btn btn-secondary btn-sm" @click="resetAll" aria-label="Reset filters">
            <RotateCcw :size="14" />
            <span>Reset</span>
          </button>
        </div>

        <!-- Score Legend -->
        <div class="legend-box">
          <div class="legend-header">Suitability Legend</div>
          <div class="legend-items">
            <div v-for="item in legend" :key="item.label" class="legend-row">
              <span class="legend-dot" :style="{ background: item.color }"></span>
              <span class="legend-label">{{ item.label }}</span>
              <span class="legend-range">{{ item.range }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Scrollable Matching Sites List -->
      <div class="sites-list-section">
        <button
          class="list-header list-header-toggle"
          @click="sitesListExpanded = !sitesListExpanded"
          :aria-expanded="sitesListExpanded"
        >
          <span>Matching Sites ({{ store.filteredSites.length }})</span>
          <ChevronDown :size="15" :class="['chevron-icon', { rotated: !sitesListExpanded }]" />
        </button>

        <template v-if="sitesListExpanded">
          <div v-if="store.loading" class="list-loading">
            <div class="loading-spinner"></div>
          </div>

          <div v-else-if="store.filteredSites.length === 0" class="list-empty">
            No sites match the active filters.
          </div>

          <div v-else class="sites-scroll">
            <button
              v-for="site in store.filteredSites"
              :key="site.site_id"
              :class="['site-list-item', { active: selectedSite?.site_id === site.site_id }]"
              @click="focusSite(site)"
            >
              <div class="sli-left">
                <span class="sli-name">{{ site.site_name }}</span>
                <span class="sli-sub">{{ site.land_type }} · {{ site.solar_irradiance_kwh }} kWh</span>
              </div>
              <span :class="['score-badge', badgeClass(site.score_category)]">
                {{ site.total_suitability_score?.toFixed(1) ?? '—' }}
              </span>
            </button>
          </div>
        </template>
      </div>
    </aside>

    <!-- Main Full-Viewport Map Area -->
    <div class="map-viewport">
      <SolarMap
        ref="mapRef"
        :sites="store.filteredSites"
        :selected-site-id="selectedSite?.site_id"
        height="100%"
        :allow-draw="true"
        initial-layer="satellite"
        @select-site="onSelectSite"
        @polygon-selected="onPolygonSelected"
      />

      <!-- Custom Polygon Analysis Summary -->
      <transition name="slide-up">
        <div v-if="polygonResult.active" class="polygon-summary-card card-compact">
          <div class="so-header">
            <div>
              <h3 class="so-title">Custom Area Analysis</h3>
              <span class="so-meta">{{ polygonResult.sites.length }} sites inside drawn polygon</span>
            </div>
            <button class="so-close" @click="polygonResult.active = false" aria-label="Close polygon summary">
              <X :size="16" />
            </button>
          </div>
          <div class="so-metrics" style="grid-template-columns: repeat(2, 1fr);">
            <div class="so-metric">
              <span>Avg Score</span>
              <strong>{{ polygonStats.avgScore }}</strong>
            </div>
            <div class="so-metric">
              <span>Site Land Area</span>
              <strong>{{ polygonStats.totalHa }} ha</strong>
            </div>
            <div class="so-metric">
              <span>Est. Capacity</span>
              <strong>{{ polygonStats.estMw }} MW</strong>
            </div>
            <div class="so-metric">
              <span>Drawn Area</span>
              <strong>{{ polygonStats.drawnHa }} ha</strong>
            </div>
          </div>
        </div>
      </transition>

      <!-- Selected Site Info Panel -->
      <transition name="slide-up">
        <div v-if="selectedSite" class="selected-overlay card-compact">
          <div class="so-header">
            <div>
              <h3 class="so-title">{{ selectedSite.site_name }}</h3>
              <span class="so-meta">{{ selectedSite.land_type }} · {{ selectedSite.region }}</span>
            </div>
            <button class="so-close" @click="selectedSite = null" aria-label="Close site panel">
              <X :size="16" />
            </button>
          </div>

          <div class="so-score-bar">
            <span class="so-score-val" :style="{ color: scoreColor(selectedSite.total_suitability_score) }">
              {{ selectedSite.total_suitability_score?.toFixed(1) ?? '—' }}
            </span>
            <span class="so-score-max">/ 100</span>
            <span :class="['score-badge', badgeClass(selectedSite.score_category)]" style="margin-left: auto;">
              {{ selectedSite.score_category }}
            </span>
          </div>

          <div class="so-metrics">
            <div class="so-metric">
              <span>Solar</span>
              <strong>{{ selectedSite.solar_irradiance_kwh }} kWh/m²</strong>
            </div>
            <div class="so-metric">
              <span>Area</span>
              <strong>{{ (selectedSite.area_sqm / 10000).toFixed(1) }} ha</strong>
            </div>
            <div class="so-metric">
              <span>Grid</span>
              <strong>{{ selectedSite.grid_distance_km }} km</strong>
            </div>
            <div class="so-metric">
              <span>Slope</span>
              <strong>{{ selectedSite.slope_degrees }}°</strong>
            </div>
            <div class="so-metric">
              <span>Road</span>
              <strong>{{ selectedSite.road_distance_km }} km</strong>
            </div>
            <div class="so-metric">
              <span>Elevation</span>
              <strong>{{ selectedSite.elevation_m }} m</strong>
            </div>
          </div>

          <router-link :to="`/sites/${selectedSite.site_id}`" class="btn btn-primary btn-sm" style="width: 100%;">
            <span>View Full Profile</span>
            <ArrowRight :size="14" />
          </router-link>
        </div>
      </transition>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, nextTick } from 'vue'
import { Filter, RotateCcw, SlidersHorizontal, Maximize2, X, ArrowRight, ChevronDown } from 'lucide-vue-next'
import { useSitesStore } from '@/stores/sites'
import { scoreColor, badgeClass } from '@/utils/scoring'
import SolarMap from '@/components/SolarMap.vue'

const store = useSitesStore()
const mapRef = ref(null)
const selectedSite = ref(null)
const mobileFiltersOpen = ref(false)
const sitesListExpanded = ref(true)
const polygonResult = ref({ active: false, sites: [], polygonAreaSqm: 0 })

const polygonStats = computed(() => {
  const list = polygonResult.value.sites
  const drawnHa = ((polygonResult.value.polygonAreaSqm || 0) / 10000).toFixed(1)
  if (!list.length) return { avgScore: '—', totalHa: '0.0', estMw: '0.0', drawnHa }
  const scored = list.filter(s => s.total_suitability_score != null)
  const avgScore = scored.length
    ? (scored.reduce((sum, s) => sum + s.total_suitability_score, 0) / scored.length).toFixed(1)
    : '—'
  const totalSqm = list.reduce((sum, s) => sum + (s.area_sqm || 0), 0)
  return {
    avgScore,
    totalHa: (totalSqm / 10000).toFixed(1),
    estMw: ((totalSqm * 0.5 * 0.1) / 1000).toFixed(1),
    drawnHa,
  }
})

function onPolygonSelected(payload) {
  polygonResult.value = payload
}

const draft = reactive({
  search: store.filters.search,
  minScore: store.filters.minScore,
  maxScore: store.filters.maxScore,
  landType: store.filters.landType,
  minIrradiance: store.filters.minIrradiance,
  minArea: store.filters.minArea,
  maxGridDistance: store.filters.maxGridDistance,
  maxSlope: store.filters.maxSlope,
})

const legend = [
  { label: 'Excellent', range: '80–100', color: '#22C55E' },
  { label: 'Good',      range: '60–79',  color: '#84CC16' },
  { label: 'Fair',      range: '40–59',  color: '#EAB308' },
  { label: 'Poor',      range: '20–39',  color: '#F97316' },
  { label: 'Very Poor', range: '0–19',   color: '#EF4444' },
]

function applyFilters() {
  store.filters.search = draft.search
  store.filters.minScore = draft.minScore
  store.filters.maxScore = draft.maxScore
  store.filters.landType = draft.landType
  store.filters.minIrradiance = draft.minIrradiance
  store.filters.minArea = draft.minArea
  store.filters.maxGridDistance = draft.maxGridDistance
  store.filters.maxSlope = draft.maxSlope
  store.fetchSites()
  if (window.innerWidth <= 900) {
    mobileFiltersOpen.value = false
  }
}

function resetAll() {
  draft.search = ''
  draft.minScore = null
  draft.maxScore = null
  draft.landType = ''
  draft.minIrradiance = null
  draft.minArea = null
  draft.maxGridDistance = null
  draft.maxSlope = null
  store.resetFilters()
}

function focusSite(site) {
  selectedSite.value = site
  mapRef.value?.focusSite(site)
  if (window.innerWidth <= 900) {
    mobileFiltersOpen.value = false
  }
}

function onSelectSite(site) {
  selectedSite.value = site
}

watch(mobileFiltersOpen, () => {
  setTimeout(() => {
    mapRef.value?.invalidate()
  }, 240)
})

onMounted(async () => {
  if (!store.sites.length) {
    await store.fetchSites()
  }
  await nextTick()
  mapRef.value?.invalidate()
})
</script>

<style scoped>
.map-page {
  display: flex;
  height: 100%;
  min-height: 0;
  width: 100%;
  overflow: hidden;
  position: relative;
}

.mobile-filter-bar {
  display: none;
}

/* Left Panel */
.map-sidebar {
  width: 320px;
  min-width: 300px;
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  z-index: 600;
}

.sidebar-top {
  padding: 16px;
  border-bottom: 1px solid var(--border-subtle);
  overflow-y: auto;
  max-height: 62%;
}

.sidebar-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.title-with-icon {
  display: flex;
  align-items: center;
  gap: 8px;
}

.icon-accent { color: var(--accent-data); }
.sidebar-title { font-size: 0.9375rem; font-weight: 600; }

.count-badge {
  font-size: 0.75rem;
  font-weight: 600;
  padding: 2px 8px;
  background: var(--primary-accent-soft);
  color: var(--primary-accent);
  border-radius: var(--radius-full);
}

.filters-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.col-2 { grid-column: 1 / -1; }

.filter-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.legend-box {
  margin-top: 14px;
  padding: 10px 12px;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.legend-header {
  font-size: 0.6875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  margin-bottom: 6px;
}

.legend-items {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px 12px;
}

.legend-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.75rem;
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.legend-label { color: var(--text-primary); }
.legend-range { margin-left: auto; color: var(--text-muted); font-size: 0.6875rem; }

/* Scrollable Site List */
.sites-list-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.list-header {
  padding: 10px 16px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
  border-bottom: 1px solid var(--border-subtle);
}

.list-header-toggle {
  width: 100%;
  background: transparent;
  border: none;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
}

.chevron-icon {
  transition: transform var(--transition-fast);
}
.chevron-icon.rotated {
  transform: rotate(-90deg);
}

.sites-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.site-list-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 10px;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  cursor: pointer;
  text-align: left;
  transition: all var(--transition-fast);
}

.site-list-item:hover {
  background: var(--bg-elevated);
}

.site-list-item.active {
  background: var(--primary-accent-soft);
  border-color: var(--primary-accent);
}

.sli-left {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.sli-name {
  font-size: 0.8125rem;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sli-sub {
  font-size: 0.75rem;
  color: var(--text-secondary);
}

.list-loading, .list-empty {
  padding: 24px 16px;
  text-align: center;
  font-size: 0.8125rem;
  color: var(--text-secondary);
}

/* Map Viewport */
.map-viewport {
  flex: 1;
  height: 100%;
  position: relative;
  min-width: 0;
}

.map-viewport :deep(.solar-map-wrapper) {
  border-radius: 0;
}

/* Floating Selected Site Panel */
.selected-overlay {
  position: absolute;
  bottom: 24px;
  right: 58px;
  z-index: 500;
  width: 300px;
  background: var(--overlay-bg);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-strong);
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.polygon-summary-card {
  position: absolute;
  top: 56px;
  right: 12px;
  z-index: 500;
  width: 280px;
  background: var(--overlay-bg);
  backdrop-filter: blur(10px);
  border: 1px solid var(--primary-accent);
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.so-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
}

.so-title { font-size: 0.9375rem; font-weight: 600; }
.so-meta { font-size: 0.75rem; color: var(--text-secondary); }

.so-close {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 2px;
}
.so-close:hover { color: var(--text-primary); }

.so-score-bar {
  display: flex;
  align-items: baseline;
  gap: 4px;
  padding: 8px 10px;
  background: var(--bg-input);
  border-radius: var(--radius-sm);
}

.so-score-val { font-size: 1.375rem; font-weight: 700; line-height: 1; }
.so-score-max { font-size: 0.75rem; color: var(--text-muted); }

.so-metrics {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.so-metric {
  background: var(--bg-input);
  padding: 7px 8px;
  border-radius: var(--radius-sm);
  display: flex;
  flex-direction: column;
  font-size: 0.75rem;
}
.so-metric span { color: var(--text-muted); font-size: 0.6875rem; }
.so-metric strong { color: var(--text-primary); font-weight: 600; margin-top: 2px; }

.slide-up-enter-active, .slide-up-leave-active {
  transition: all 0.2s ease;
}
.slide-up-enter-from, .slide-up-leave-to {
  opacity: 0;
  transform: translateY(12px);
}

@media (max-width: 900px) {
  .map-page {
    flex-direction: column;
  }
  .mobile-filter-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 12px;
    background: var(--bg-sidebar);
    border-bottom: 1px solid var(--border-subtle);
  }
  .count-pill {
    background: var(--primary-accent);
    color: var(--primary-accent-text);
    font-weight: 700;
    font-size: 0.6875rem;
    padding: 1px 6px;
    border-radius: 999px;
  }
  .map-sidebar {
    position: absolute;
    top: 48px;
    left: 0;
    right: 0;
    bottom: 0;
    width: 100%;
    transform: translateY(-110%);
    transition: transform var(--transition-base);
    z-index: 800;
  }
  .map-sidebar.mobile-open {
    transform: translateY(0);
  }
  .selected-overlay {
    left: 12px;
    right: 12px;
    bottom: 16px;
    width: auto;
  }
}
</style>
