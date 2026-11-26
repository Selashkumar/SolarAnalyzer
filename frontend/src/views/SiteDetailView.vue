<template>
  <div class="detail-page">
    <!-- Loading Skeleton -->
    <div v-if="store.loading" class="skeleton-wrap">
      <div class="skeleton" style="height: 96px;"></div>
      <div class="detail-grid">
        <div class="skeleton" style="height: 280px;"></div>
        <div class="skeleton" style="height: 280px;"></div>
      </div>
    </div>

    <!-- Error State -->
    <div v-else-if="store.error && !site" class="card empty-state">
      <AlertCircle :size="32" style="color: var(--score-very-poor);" />
      <h3>Unable to load site details</h3>
      <p>{{ store.error }}</p>
      <router-link to="/sites" class="btn btn-primary btn-sm">Back to Sites</router-link>
    </div>

    <!-- Site Profile -->
    <template v-else-if="site">
      <!-- Breadcrumb -->
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <router-link to="/sites" class="back-btn">
          <ArrowLeft :size="15" />
          <span>Back to Sites</span>
        </router-link>
        <span class="sep">/</span>
        <span class="crumb-current">{{ site.site_name }}</span>
      </nav>

      <!-- Hero Header -->
      <div class="card hero-card">
        <div class="hero-left">
          <div class="hero-badges">
            <span class="meta-tag">{{ site.land_type }}</span>
            <span class="meta-tag">{{ site.region }}</span>
          </div>
          <h1 class="hero-title">{{ site.site_name }}</h1>
          <div class="hero-coords">
            <MapPin :size="15" />
            <span class="mono">{{ site.latitude?.toFixed(4) }}, {{ site.longitude?.toFixed(4) }}</span>
            <span>·</span>
            <span>Elevation {{ site.elevation_m }} m</span>
          </div>
        </div>

        <div class="hero-right">
          <div class="score-display">
            <span class="score-big" :style="{ color: scoreColor(site.total_suitability_score) }">
              {{ site.total_suitability_score?.toFixed(1) ?? '—' }}
            </span>
            <span class="score-outof">/ 100</span>
          </div>
          <span :class="['score-badge', badgeClass(site.score_category)]">
            {{ site.score_category || 'Unscored' }}
          </span>
        </div>
      </div>

      <!-- Main Grid: Parameters + Score Breakdown -->
      <div class="detail-grid">
        <!-- A. Site Parameters -->
        <div class="card">
          <h2 class="section-title">Site Parameters</h2>
          <p class="section-subtitle">Raw geospatial and environmental measurements</p>

          <div class="param-list">
            <div class="param-row">
              <div class="param-left"><Sun :size="16" class="p-icon solar" /><span>Solar Irradiance</span></div>
              <strong class="param-val">{{ site.solar_irradiance_kwh }} kWh/m²/day</strong>
            </div>
            <div class="param-row">
              <div class="param-left"><Maximize :size="16" class="p-icon data" /><span>Land Area</span></div>
              <strong class="param-val">{{ site.area_sqm?.toLocaleString() }} m² ({{ (site.area_sqm / 10000).toFixed(2) }} ha)</strong>
            </div>
            <div class="param-row">
              <div class="param-left"><Zap :size="16" class="p-icon purple" /><span>Grid Distance</span></div>
              <strong class="param-val">{{ site.grid_distance_km }} km</strong>
            </div>
            <div class="param-row">
              <div class="param-left"><Mountain :size="16" class="p-icon green" /><span>Terrain Slope</span></div>
              <strong class="param-val">{{ site.slope_degrees }}°</strong>
            </div>
            <div class="param-row">
              <div class="param-left"><ArrowUpDown :size="16" class="p-icon slate" /><span>Elevation</span></div>
              <strong class="param-val">{{ site.elevation_m }} m ASL</strong>
            </div>
            <div class="param-row">
              <div class="param-left"><Route :size="16" class="p-icon amber" /><span>Road Distance</span></div>
              <strong class="param-val">{{ site.road_distance_km }} km</strong>
            </div>
            <div class="param-row">
              <div class="param-left"><Layers :size="16" class="p-icon data" /><span>Land Type</span></div>
              <strong class="param-val">{{ site.land_type }}</strong>
            </div>
          </div>
        </div>

        <!-- B. Score Breakdown -->
        <div class="card">
          <div class="breakdown-head">
            <div>
              <h2 class="section-title">Score Breakdown</h2>
              <p class="section-subtitle">Normalized factor scores and weighted contributions</p>
            </div>
            <div v-if="site.total_suitability_score != null" class="final-score-pill">
              Final: {{ site.total_suitability_score.toFixed(1) }}
            </div>
          </div>

          <div v-if="site.score_breakdown" class="breakdown-list">
            <div v-for="factor in factors" :key="factor.key" class="factor-item">
              <div class="factor-top">
                <span class="factor-name">{{ factor.label }}</span>
                <div class="factor-nums">
                  <span class="factor-weight">{{ (factorWeight(factor) * 100).toFixed(0) }}% weight</span>
                  <span class="factor-contrib">+{{ (site.score_breakdown[factor.key] * factorWeight(factor)).toFixed(1) }} pts</span>
                  <span class="factor-score" :style="{ color: scoreColor(site.score_breakdown[factor.key]) }">
                    {{ site.score_breakdown[factor.key]?.toFixed(1) }}
                  </span>
                </div>
              </div>
              <div class="factor-track">
                <div
                  class="factor-fill"
                  :style="{
                    width: `${site.score_breakdown[factor.key]}%`,
                    background: scoreColor(site.score_breakdown[factor.key])
                  }"
                ></div>
              </div>
            </div>

            <div v-if="site.parameters_snapshot" class="snapshot-box">
              <span class="snapshot-label">Analysis Weights Snapshot</span>
              <div class="snapshot-pills">
                <span v-for="(val, key) in site.parameters_snapshot" :key="key" class="weight-pill">
                  {{ key.replace('_weight', '') }}: {{ (val * 100).toFixed(0) }}%
                </span>
              </div>
            </div>
          </div>

          <div v-else class="empty-box">
            <p>No analysis results available for this site.</p>
            <router-link to="/analyze" class="btn btn-primary btn-sm">Run Analysis</router-link>
          </div>
        </div>
      </div>

      <!-- C. Location Map (Explicit height, ResizeObserver-backed SolarMap) -->
      <div class="card">
        <div class="map-head">
          <div>
            <h2 class="section-title">Site Location</h2>
            <p class="section-subtitle mono">{{ site.latitude?.toFixed(6) }}, {{ site.longitude?.toFixed(6) }}</p>
          </div>
          <router-link to="/map" class="btn btn-secondary btn-sm">Open Full Map</router-link>
        </div>

        <SolarMap
          :sites="[site]"
          :selected-site-id="site.site_id"
          height="360px"
          :show-search="false"
          :show-legend="false"
          :allow-cluster="false"
          initial-layer="satellite"
        />
      </div>

      <!-- D. Estimated Solar Capacity -->
      <div class="card">
        <h2 class="section-title">Estimated Solar Capacity</h2>
        <p class="section-subtitle" style="margin-bottom: 16px;">
          Based on 50% ground coverage ratio, 100 W/m² panel density, and 350W module rating
        </p>

        <div class="capacity-grid">
          <div class="capacity-box">
            <Zap :size="20" class="cap-icon solar" />
            <div class="cap-val">{{ estimatedMW.toFixed(2) }} <span>MW</span></div>
            <div class="cap-label">Installed Capacity</div>
          </div>
          <div class="capacity-box">
            <Grid :size="20" class="cap-icon data" />
            <div class="cap-val">{{ estimatedPanels.toLocaleString() }} <span>panels</span></div>
            <div class="cap-label">Estimated Panel Count (350W)</div>
          </div>
          <div class="capacity-box">
            <Home :size="20" class="cap-icon green" />
            <div class="cap-val">{{ estimatedHomes.toLocaleString() }} <span>homes</span></div>
            <div class="cap-label">Estimated Homes Powered</div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  ArrowLeft, MapPin, Sun, Maximize, Zap, Mountain, Route,
  Layers, ArrowUpDown, Grid, Home, AlertCircle
} from 'lucide-vue-next'
import { useSitesStore } from '@/stores/sites'
import { scoreColor, badgeClass, estimateSolarCapacity } from '@/utils/scoring'
import SolarMap from '@/components/SolarMap.vue'

const route = useRoute()
const store = useSitesStore()
const site = ref(null)

const factors = [
  { key: 'solar_irradiance_score', snapKey: 'solar_weight', label: 'Solar Irradiance', defaultWeight: 0.35 },
  { key: 'area_score', snapKey: 'area_weight', label: 'Land Area', defaultWeight: 0.25 },
  { key: 'grid_distance_score', snapKey: 'grid_weight', label: 'Grid Distance', defaultWeight: 0.20 },
  { key: 'slope_score', snapKey: 'slope_weight', label: 'Terrain Slope', defaultWeight: 0.15 },
  { key: 'infrastructure_score', snapKey: 'infra_weight', label: 'Road Access', defaultWeight: 0.05 },
]

function factorWeight(factor) {
  const snap = site.value?.parameters_snapshot
  if (snap && snap[factor.snapKey] !== undefined) {
    return Number(snap[factor.snapKey])
  }
  return factor.defaultWeight
}

const capacity = computed(() => estimateSolarCapacity(site.value?.area_sqm))
const estimatedMW = computed(() => capacity.value.mw)
const estimatedPanels = computed(() => capacity.value.panels)
const estimatedHomes = computed(() => capacity.value.homes)

async function loadSite(id) {
  site.value = await store.fetchSiteById(parseInt(id, 10))
}

onMounted(() => {
  loadSite(route.params.id)
})

watch(() => route.params.id, (newId) => {
  if (newId) loadSite(newId)
})
</script>

<style scoped>
.detail-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
  min-width: 0;
}

.detail-page .card {
  min-width: 0;
  overflow: hidden;
}

.skeleton-wrap {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.breadcrumb {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 0.875rem;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--accent-data);
  font-weight: 500;
}

.sep { color: var(--text-muted); }
.crumb-current { color: var(--text-secondary); }

/* Hero Card */
.hero-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 20px;
}

.hero-badges {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.meta-tag {
  font-size: 0.75rem;
  font-weight: 600;
  padding: 3px 10px;
  background: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-full);
  color: var(--text-secondary);
}

.hero-title {
  font-size: 1.625rem;
  font-weight: 700;
}

.hero-coords {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-secondary);
  font-size: 0.875rem;
  margin-top: 6px;
}

.mono { font-family: var(--font-mono); }

.hero-right {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}

.score-display {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.score-big {
  font-size: 2.75rem;
  font-weight: 800;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}

.score-outof {
  font-size: 0.9375rem;
  color: var(--text-muted);
}

/* Grid */
.detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr);
  gap: 20px;
}

.section-title { font-size: 1rem; font-weight: 600; }
.section-subtitle { font-size: 0.8125rem; color: var(--text-secondary); margin-top: 2px; }

.param-list {
  margin-top: 14px;
  display: flex;
  flex-direction: column;
}

.param-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 11px 0;
  border-bottom: 1px solid var(--row-divider);
  font-size: 0.875rem;
}
.param-row:last-child { border-bottom: none; }

.param-left {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-secondary);
}

.p-icon.solar { color: var(--solar-accent); }
.p-icon.data { color: var(--primary-accent); }
.p-icon.purple { color: #8B5CF6; }
.p-icon.green { color: var(--success-color); }
.p-icon.amber { color: var(--warning-color); }
.p-icon.slate { color: var(--text-secondary); }

.param-val { color: var(--text-primary); font-weight: 600; }

/* Score Breakdown */
.breakdown-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 16px;
}

.final-score-pill {
  font-size: 0.8125rem;
  font-weight: 700;
  padding: 4px 12px;
  background: var(--primary-accent-soft);
  color: var(--primary-accent);
  border-radius: var(--radius-full);
}

.breakdown-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.factor-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
  font-size: 0.875rem;
  gap: 8px;
}

.factor-name { font-weight: 500; }

.factor-nums {
  display: flex;
  align-items: center;
  gap: 10px;
  font-variant-numeric: tabular-nums;
}

.factor-weight { font-size: 0.75rem; color: var(--text-muted); }
.factor-contrib { font-size: 0.75rem; color: var(--text-secondary); }
.factor-score { font-weight: 700; min-width: 36px; text-align: right; }

.factor-track {
  height: 8px;
  background: var(--bg-input);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.factor-fill {
  height: 100%;
  border-radius: var(--radius-full);
  transition: width 0.5s ease;
}

.snapshot-box {
  margin-top: 8px;
  padding-top: 14px;
  border-top: 1px solid var(--border-subtle);
}

.snapshot-label {
  display: block;
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-bottom: 8px;
}

.snapshot-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.weight-pill {
  font-size: 0.75rem;
  padding: 3px 10px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-full);
  color: var(--text-secondary);
}

/* Map Card */
.map-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
  gap: 12px;
}

/* Capacity */
.capacity-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.capacity-box {
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.cap-icon.solar { color: #F59E0B; }
.cap-icon.data { color: #38BDF8; }
.cap-icon.green { color: #22C55E; }

.cap-val {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-primary);
  font-variant-numeric: tabular-nums;
}
.cap-val span {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text-secondary);
}

.cap-label {
  font-size: 0.8125rem;
  color: var(--text-secondary);
}

.empty-state, .empty-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 10px;
  padding: 32px 16px;
  color: var(--text-secondary);
}

@media (max-width: 960px) {
  .detail-grid, .capacity-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .hero-right {
    align-items: flex-start;
  }
}

@media (max-width: 767px) {
  .detail-page { gap: 14px; }
  .detail-page .card { padding: 16px; }
  .hero-title { font-size: 1.35rem; }
  .score-big { font-size: 2.25rem; }
  .factor-top {
    flex-wrap: wrap;
    gap: 4px;
  }
  .param-row {
    gap: 10px;
    flex-wrap: wrap;
  }
}
</style>
