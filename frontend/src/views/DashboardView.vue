<template>
  <div class="dashboard-page">
    <!-- Page Header -->
    <div class="page-header">
      <div>
        <h1 class="page-title">Solar Site Analyzer</h1>
        <p class="page-subtitle">
          Geospatial suitability intelligence across {{ store.statistics?.total_sites || 50 }} candidate solar sites in Tamil Nadu
        </p>
      </div>
      <div class="header-actions">
        <button class="btn btn-secondary" @click="datasetModalOpen = true">
          <Upload :size="15" />
          <span>Upload Dataset</span>
        </button>
        <button class="btn btn-primary" @click="handleRunAnalysis" :disabled="store.analyzing">
          <Play :size="15" />
          <span>{{ store.analyzing ? 'Analyzing...' : 'Run Analysis' }}</span>
          <ArrowRight v-if="!store.analyzing" :size="15" />
        </button>
        <button class="btn btn-secondary" @click="store.downloadExport('csv')" :disabled="!store.allSitesCache.length">
          <Download :size="15" />
          <span>Export CSV</span>
        </button>
      </div>
    </div>

    <!-- Error State -->
    <div v-if="store.error" class="alert alert-error">
      <AlertCircle :size="18" />
      <span>{{ store.error }}</span>
    </div>

    <!-- KPI Section -->
    <section class="kpi-grid" aria-label="Key performance indicators">
      <StatCard
        title="Total Sites"
        :value="store.statistics?.total_sites ?? store.allSitesCache.length ?? 0"
        icon="map"
        accent="data"
        visual="wave"
        :loading="store.loading && !store.statistics"
      />
      <StatCard
        title="Average Score"
        :value="store.statistics?.avg_total_score != null ? store.statistics.avg_total_score.toFixed(1) : '—'"
        icon="activity"
        accent="excellent"
        visual="wave"
        :loading="store.loading && !store.statistics"
      />
      <StatCard
        title="Excellent Sites"
        :value="store.statistics?.score_distribution?.excellent ?? 0"
        icon="check"
        accent="purple"
        visual="bars"
        subtitle="Score ≥ 80"
        :loading="store.loading && !store.statistics"
      />
      <StatCard
        title="Highest Score"
        :value="store.statistics?.max_total_score != null ? store.statistics.max_total_score.toFixed(1) : '—'"
        icon="award"
        accent="solar"
        visual="bars"
        :loading="store.loading && !store.statistics"
      />
    </section>

    <!-- Middle Row: Interactive Site Map + Selected Site Summary -->
    <section class="map-summary-grid">
      <!-- A. Interactive Site Map -->
      <div class="card map-panel">
        <div class="section-header">
          <div class="title-with-icon">
            <div class="header-icon-box blue">
              <Map :size="17" />
            </div>
            <div>
              <h2 class="section-title">Interactive Site Map</h2>
              <p class="section-subtitle">Explore and analyze potential solar sites</p>
            </div>
          </div>

          <div class="map-header-controls">
            <div class="header-layer-pills" role="group" aria-label="Map base layer">
              <button
                v-for="l in mapLayers"
                :key="l.id"
                :class="['pill-tab', { active: currentMapLayer === l.id }]"
                @click="switchMapLayer(l.id)"
              >
                {{ l.label }}
              </button>
            </div>
            <router-link to="/map" class="btn btn-secondary btn-sm icon-only-btn" title="Open full map" aria-label="Open full map">
              <Maximize2 :size="14" />
            </router-link>
          </div>
        </div>

        <SolarMap
          ref="dashMapRef"
          :sites="store.allSitesCache"
          :selected-site-id="activeSite?.site_id"
          height="390px"
          :show-search="false"
          :show-layer-bar="false"
          initial-layer="satellite"
          @select-site="onSelectSite"
        />
      </div>

      <!-- B. Selected Site Summary -->
      <div class="card selected-panel">
        <div class="section-header">
          <div class="title-with-icon">
            <div class="header-icon-box slate">
              <BarChart3 :size="17" />
            </div>
            <h2 class="section-title">Selected Site Summary</h2>
          </div>
          <router-link v-if="activeSite" :to="`/sites/${activeSite.site_id}`" class="view-all-link">
            <span>View All</span>
            <ArrowRight :size="13" />
          </router-link>
        </div>

        <div v-if="activeSite" class="selected-body">
          <!-- Solar Farm Banner -->
          <div class="site-banner-wrap">
            <img src="/solar-banner.jpg" alt="Solar site visual" class="site-banner-img" />
          </div>

          <div class="selected-hero">
            <div class="selected-title-group">
              <h3 class="selected-name">{{ activeSite.site_name }}</h3>
              <span class="selected-meta">{{ activeSite.land_type }} · {{ activeSite.region }}</span>
            </div>
            <span :class="['score-badge', badgeClass(activeSite.score_category)]">
              {{ activeSite.score_category || 'Unscored' }}
            </span>
          </div>

          <!-- Circular Ring + Compact Metrics -->
          <div class="summary-split">
            <div class="ring-col">
              <svg viewBox="0 0 100 100" class="progress-ring-svg">
                <circle cx="50" cy="50" r="42" class="ring-track" />
                <circle
                  cx="50"
                  cy="50"
                  r="42"
                  class="ring-fill"
                  :stroke="scoreColor(activeSite.total_suitability_score)"
                  :stroke-dasharray="ringCircumference"
                  :stroke-dashoffset="ringOffset(activeSite.total_suitability_score)"
                />
              </svg>
              <div class="ring-center-text">
                <span class="ring-val">{{ activeSite.total_suitability_score?.toFixed(1) ?? '—' }}</span>
                <span class="ring-max">/100</span>
              </div>
            </div>

            <div class="compact-metrics">
              <div class="cm-row">
                <Sun :size="14" class="m-icon solar" />
                <span class="cm-label">Solar Irradiance</span>
                <strong class="cm-val">{{ activeSite.solar_irradiance_kwh }} kWh/m²</strong>
              </div>
              <div class="cm-row">
                <Maximize :size="14" class="m-icon data" />
                <span class="cm-label">Land Area</span>
                <strong class="cm-val">{{ activeSite.area_sqm?.toLocaleString() }} m² ({{ (activeSite.area_sqm / 10000).toFixed(1) }} ha)</strong>
              </div>
              <div class="cm-row">
                <Zap :size="14" class="m-icon purple" />
                <span class="cm-label">Grid Distance</span>
                <strong class="cm-val">{{ activeSite.grid_distance_km }} km</strong>
              </div>
              <div class="cm-row">
                <Mountain :size="14" class="m-icon green" />
                <span class="cm-label">Terrain Slope</span>
                <strong class="cm-val">{{ activeSite.slope_degrees }}°</strong>
              </div>
              <div class="cm-row">
                <Route :size="14" class="m-icon amber" />
                <span class="cm-label">Road Access</span>
                <strong class="cm-val">{{ activeSite.road_distance_km }} km</strong>
              </div>
            </div>
          </div>

          <router-link :to="`/sites/${activeSite.site_id}`" class="btn btn-secondary" style="width: 100%; margin-top: auto;">
            <span>View Details</span>
            <ArrowRight :size="15" />
          </router-link>
        </div>

        <div v-else class="empty-box">
          <MapPin :size="28" />
          <p>Select a site on the map to inspect its suitability breakdown.</p>
        </div>
      </div>
    </section>

    <!-- Bottom 3-Column Row: Score Distribution, Factor Performance, Top 10 Sites -->
    <section class="bottom-three-grid">
      <!-- C. Score Distribution -->
      <div class="card">
        <div class="section-header">
          <div class="title-with-icon">
            <div class="header-icon-box slate"><PieChart :size="16" /></div>
            <h2 class="section-title">Score Distribution</h2>
          </div>
        </div>
        <DistributionChart
          v-if="store.statistics?.score_distribution"
          :data="store.statistics.score_distribution"
          :avg-score="store.statistics.avg_total_score"
          :total-sites="store.statistics.total_sites"
        />
        <div v-else class="skeleton" style="height: 180px;"></div>
      </div>

      <!-- D. Factor Performance -->
      <div class="card">
        <div class="section-header">
          <div class="title-with-icon">
            <div class="header-icon-box slate"><BarChart2 :size="16" /></div>
            <div>
              <h2 class="section-title">Factor Performance</h2>
              <p class="section-subtitle">Average normalized score per factor</p>
            </div>
          </div>
        </div>
        <FactorChart v-if="store.statistics?.avg_solar_score != null" :stats="store.statistics" />
        <div v-else class="skeleton" style="height: 205px;"></div>
      </div>

      <!-- E. Top 10 Recommended Sites -->
      <div class="card top10-card">
        <div class="section-header">
          <div class="title-with-icon">
            <div class="header-icon-box amber"><Trophy :size="16" /></div>
            <h2 class="section-title">Top 10 Recommended Sites</h2>
          </div>
          <router-link to="/sites" class="view-all-link">
            <span>View All</span>
            <ArrowRight :size="13" />
          </router-link>
        </div>

        <div v-if="store.loading && !store.topSites.length" class="skeleton" style="height: 220px;"></div>

        <div v-else-if="store.topSites.length === 0" class="empty-box">
          <p>No ranked sites available yet.</p>
        </div>

        <template v-else>
          <!-- Desktop / Tablet Table -->
          <div class="top10-scroll desktop-top10">
            <table class="mini-rank-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Site Name</th>
                  <th>Score</th>
                  <th>Category</th>
                  <th>Land Type</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(site, idx) in store.topSites"
                  :key="site.site_id"
                  class="mini-row"
                  @click="$router.push(`/sites/${site.site_id}`)"
                >
                  <td class="mr-rank">{{ idx + 1 }}</td>
                  <td class="mr-name">{{ site.site_name }}</td>
                  <td class="mr-score">{{ site.total_suitability_score?.toFixed(1) }}</td>
                  <td>
                    <span :class="['score-badge', badgeClass(site.score_category)]">
                      {{ site.score_category }}
                    </span>
                  </td>
                  <td class="mr-type">{{ site.land_type }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Mobile Ranked Cards -->
          <div class="mobile-top10-list">
            <div
              v-for="(site, idx) in store.topSites"
              :key="site.site_id"
              class="mobile-top10-card"
              @click="$router.push(`/sites/${site.site_id}`)"
            >
              <div class="mt10-top">
                <span class="mt10-rank">#{{ idx + 1 }}</span>
                <span class="mt10-name">{{ site.site_name }}</span>
                <span class="mt10-score">{{ site.total_suitability_score?.toFixed(1) }}</span>
              </div>
              <div class="mt10-bottom">
                <span :class="['score-badge', badgeClass(site.score_category)]">
                  {{ site.score_category }}
                </span>
                <span class="mt10-type">{{ site.land_type }}</span>
                <span class="mt10-link">
                  View Details
                  <ArrowRight :size="12" />
                </span>
              </div>
            </div>
          </div>
        </template>
      </div>
    </section>

    <!-- Spatial Scatter Analysis Row -->
    <section class="card">
      <div class="section-header">
        <div class="title-with-icon">
          <div class="header-icon-box blue"><ScatterChart :size="16" /></div>
          <div>
            <h2 class="section-title">Solar Irradiance vs. Land Area</h2>
            <p class="section-subtitle">Spatial correlation across all {{ store.allSitesCache.length }} sites colored by suitability tier</p>
          </div>
        </div>
      </div>
      <IrradianceAreaScatter v-if="store.allSitesCache.length" :sites="store.allSitesCache" />
      <div v-else class="skeleton" style="height: 245px;"></div>
    </section>

    <!-- Dataset Upload / Inspector Modal -->
    <DatasetModal :open="datasetModalOpen" @close="datasetModalOpen = false" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import {
  Upload, Play, Download, AlertCircle, Maximize2, ArrowRight,
  MapPin, Sun, Maximize, Zap, Mountain, Route, Map, BarChart3,
  PieChart, BarChart2, Trophy, ScatterChart
} from 'lucide-vue-next'
import { useSitesStore } from '@/stores/sites'
import { scoreColor, badgeClass } from '@/utils/scoring'
import StatCard from '@/components/StatCard.vue'
import SolarMap from '@/components/SolarMap.vue'
import DatasetModal from '@/components/DatasetModal.vue'
import DistributionChart from '@/components/charts/DistributionChart.vue'
import FactorChart from '@/components/charts/FactorChart.vue'
import IrradianceAreaScatter from '@/components/charts/IrradianceAreaScatter.vue'

const store = useSitesStore()
const selectedSite = ref(null)
const datasetModalOpen = ref(false)
const dashMapRef = ref(null)
const currentMapLayer = ref('satellite')

const mapLayers = [
  { id: 'satellite', label: 'Satellite' },
  { id: 'terrain', label: 'Terrain' },
  { id: 'street', label: 'Map' },
]

const activeSite = computed(() => selectedSite.value || store.topSites[0] || null)

const ringCircumference = 2 * Math.PI * 42

function ringOffset(score) {
  const pct = Math.max(0, Math.min(100, Number(score || 0)))
  return ringCircumference * (1 - pct / 100)
}

function switchMapLayer(id) {
  currentMapLayer.value = id
  dashMapRef.value?.setBaseLayer(id)
}

function onSelectSite(site) {
  selectedSite.value = site
}

async function handleRunAnalysis() {
  await store.triggerAnalysis()
}

watch(() => store.topSites, (list) => {
  if (!selectedSite.value && list.length) {
    selectedSite.value = list[0]
  }
})

onMounted(async () => {
  await Promise.all([store.fetchSites(), store.fetchStatistics()])
})
</script>

<style scoped>
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
  min-width: 0;
}

.dashboard-page .card {
  min-width: 0;
  overflow: hidden;
}

.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px;
}

.page-title {
  font-size: 1.5rem;
  font-weight: 700;
}

.page-subtitle {
  font-size: 0.875rem;
  color: var(--text-secondary);
  margin-top: 3px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

/* KPI Grid */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

/* Map + Selected Site Grid */
.map-summary-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr);
  gap: 20px;
}

.map-panel, .selected-panel {
  display: flex;
  flex-direction: column;
  padding: 20px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.title-with-icon {
  display: flex;
  align-items: center;
  gap: 10px;
}

.header-icon-box {
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.header-icon-box.blue { background: var(--primary-accent-soft); color: var(--primary-accent); }
.header-icon-box.slate { background: var(--surface-secondary); color: var(--primary-accent); }
.header-icon-box.amber { background: rgba(245, 158, 11, 0.14); color: var(--solar-accent); }

.section-title { font-size: 0.9375rem; font-weight: 600; }
.section-subtitle { font-size: 0.75rem; color: var(--text-secondary); margin-top: 1px; }

.map-header-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-layer-pills {
  display: inline-flex;
  background: var(--surface-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-full);
  padding: 3px;
  gap: 2px;
}

.pill-tab {
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 500;
  padding: 4px 12px;
  border-radius: var(--radius-full);
  cursor: pointer;
  transition: all var(--transition-fast);
}
.pill-tab:hover { color: var(--text-primary); }
.pill-tab.active {
  background: var(--primary-accent);
  color: var(--primary-accent-text);
  font-weight: 600;
}

.icon-only-btn {
  padding: 6px 8px;
}

.view-all-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--primary-accent);
}

/* Selected Site Summary */
.selected-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.site-banner-wrap {
  width: 100%;
  height: 108px;
  border-radius: var(--radius-lg);
  overflow: hidden;
  border: 1px solid var(--border-color);
}

.site-banner-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.selected-hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.selected-name { font-size: 1.0625rem; font-weight: 700; }
.selected-meta { font-size: 0.75rem; color: var(--text-secondary); }

.summary-split {
  display: flex;
  align-items: center;
  gap: 16px;
}

.ring-col {
  position: relative;
  width: 102px;
  height: 102px;
  flex-shrink: 0;
}

.progress-ring-svg {
  width: 100%;
  height: 100%;
  transform: rotate(-90deg);
}

.ring-track {
  fill: none;
  stroke: var(--surface-secondary);
  stroke-width: 8;
}

.ring-fill {
  fill: none;
  stroke-width: 8;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.45s ease;
}

.ring-center-text {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.ring-val {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}

.ring-max {
  font-size: 0.6875rem;
  color: var(--text-muted);
  margin-top: 2px;
}

.compact-metrics {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.cm-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.75rem;
}

.cm-label {
  color: var(--text-secondary);
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cm-val {
  color: var(--text-primary);
  font-weight: 600;
  white-space: nowrap;
}

.m-icon { flex-shrink: 0; }
.m-icon.solar { color: var(--solar-accent); }
.m-icon.data { color: var(--primary-accent); }
.m-icon.purple { color: #8B5CF6; }
.m-icon.green { color: var(--success-color); }
.m-icon.amber { color: var(--warning-color); }

/* Bottom 3-Column Grid */
.bottom-three-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr) minmax(0, 1.15fr);
  gap: 20px;
}

.bottom-three-grid > .card {
  padding: 20px;
}

.top10-card {
  display: flex;
  flex-direction: column;
}

.top10-scroll {
  overflow-x: auto;
  max-height: 235px;
  overflow-y: auto;
}

.mini-rank-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.78rem;
}

.mini-rank-table th {
  text-align: left;
  padding: 7px 6px;
  font-size: 0.6875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--text-secondary);
  border-bottom: 1px solid var(--border-color);
  position: sticky;
  top: 0;
  background: var(--card-background);
}

.mini-rank-table td {
  padding: 8px 6px;
  border-bottom: 1px solid var(--row-divider);
  vertical-align: middle;
}

.mini-row {
  cursor: pointer;
  transition: background var(--transition-fast);
}
.mini-row:hover {
  background: var(--surface-secondary);
}

.mr-rank { font-weight: 700; color: var(--text-secondary); width: 24px; }
.mr-name { font-weight: 600; color: var(--text-primary); max-width: 135px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.mr-score { font-weight: 700; color: var(--text-primary); font-variant-numeric: tabular-nums; }
.mr-type { color: var(--text-secondary); white-space: nowrap; }

.empty-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 32px 16px;
  color: var(--text-secondary);
  gap: 8px;
}

.mobile-top10-list {
  display: none;
}

/* Responsive */
@media (max-width: 1280px) {
  .bottom-three-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .top10-card {
    grid-column: 1 / -1;
  }
}

@media (max-width: 1023px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .map-summary-grid { grid-template-columns: minmax(0, 1fr); }
}

@media (max-width: 767px) {
  .dashboard-page {
    gap: 14px;
  }
  .page-header {
    gap: 12px;
  }
  .page-title {
    font-size: 1.25rem;
  }
  .header-actions {
    width: 100%;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }
  .header-actions .btn-primary {
    grid-column: 1 / -1;
  }
  .kpi-grid {
    gap: 10px;
  }
  .map-panel, .selected-panel, .bottom-three-grid > .card, .dashboard-page > .card {
    padding: 16px;
  }
  .section-header {
    flex-wrap: wrap;
    gap: 8px;
  }
  .map-header-controls {
    width: 100%;
    justify-content: space-between;
  }
  .pill-tab {
    padding: 4px 10px;
    font-size: 0.72rem;
  }
  .bottom-three-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 14px;
  }
  .desktop-top10 {
    display: none;
  }
  .mobile-top10-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .mobile-top10-card {
    padding: 12px;
    background: var(--surface-secondary);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    display: flex;
    flex-direction: column;
    gap: 8px;
    cursor: pointer;
  }
  .mt10-top {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .mt10-rank {
    font-weight: 700;
    font-size: 0.8125rem;
    color: var(--primary-accent);
  }
  .mt10-name {
    flex: 1;
    font-weight: 600;
    font-size: 0.875rem;
    color: var(--text-primary);
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .mt10-score {
    font-weight: 700;
    font-size: 0.9375rem;
    color: var(--text-primary);
    font-variant-numeric: tabular-nums;
  }
  .mt10-bottom {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .mt10-type {
    font-size: 0.75rem;
    color: var(--text-secondary);
    flex: 1;
  }
  .mt10-link {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--primary-accent);
  }
}

@media (max-width: 479px) {
  .summary-split {
    flex-direction: column;
    align-items: stretch;
  }
  .ring-col {
    margin: 0 auto;
  }
}

@media (max-width: 359px) {
  .kpi-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .header-actions {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
