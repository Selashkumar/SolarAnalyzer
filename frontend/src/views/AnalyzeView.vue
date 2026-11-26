<template>
  <div class="analyze-page">
    <!-- Header -->
    <div class="page-header">
      <div>
        <h1 class="page-title">Custom Suitability Analysis</h1>
        <p class="page-subtitle">
          Adjust factor weights to reprioritize spatial criteria and recalculate all 50 site scores
        </p>
      </div>
      <button class="btn btn-secondary btn-sm" @click="handleReset">
        <RotateCcw :size="14" />
        <span>Reset to Default</span>
      </button>
    </div>

    <!-- Error / Success Feedback -->
    <div v-if="store.error" class="alert alert-error">
      <AlertCircle :size="18" />
      <span>{{ store.error }}</span>
    </div>

    <div class="analyze-grid">
      <!-- Left: Weight Sliders -->
      <div class="card">
        <div class="section-header">
          <div>
            <h2 class="section-title">Scoring Weights</h2>
            <p class="section-subtitle">All factor weights must sum to exactly 100%</p>
          </div>
          <div :class="['total-pill', store.weightsValid ? 'valid' : 'invalid']">
            <component :is="store.weightsValid ? CheckCircle2 : AlertTriangle" :size="15" />
            <span>{{ (store.weightsSum * 100).toFixed(1) }}%</span>
          </div>
        </div>

        <div class="sliders-list">
          <div v-for="factor in factors" :key="factor.key" class="slider-item">
            <div class="slider-top">
              <div class="slider-label-wrap">
                <component :is="factor.icon" :size="16" :style="{ color: factor.color }" />
                <span class="slider-label">{{ factor.label }}</span>
              </div>
              <span class="slider-pct" :style="{ color: factor.color }">
                {{ (store.weights[factor.key] * 100).toFixed(0) }}%
              </span>
            </div>
            <input
              v-model.number="store.weights[factor.key]"
              type="range"
              class="slider"
              min="0"
              max="1"
              step="0.01"
              :style="{ '--thumb-color': factor.color }"
              :aria-label="`${factor.label} weight`"
            />
            <div class="slider-hint">{{ factor.description }}</div>
          </div>
        </div>

        <!-- Presets -->
        <div class="presets-box">
          <span class="presets-label">Strategy Presets</span>
          <div class="presets-row">
            <button
              v-for="p in presets"
              :key="p.id"
              class="btn btn-secondary btn-sm"
              @click="applyPreset(p.weights)"
            >
              {{ p.label }}
            </button>
          </div>
        </div>

        <!-- Run Analysis Action -->
        <div class="action-row">
          <button
            class="btn btn-primary"
            style="flex: 1; padding: 11px 18px;"
            @click="handleRunAnalysis"
            :disabled="!store.weightsValid || store.analyzing"
          >
            <Play v-if="!store.analyzing" :size="16" />
            <span v-else class="loading-spinner" style="width: 16px; height: 16px;"></span>
            <span>{{ store.analyzing ? 'Recalculating Scores...' : 'Run Analysis' }}</span>
          </button>
        </div>
      </div>

      <!-- Right: Formula, Weight Visualization & Reference -->
      <div class="right-column">
        <!-- Live Formula & Weight Contribution -->
        <div class="card">
          <h2 class="section-title">Scoring Formula & Weight Contribution</h2>
          <p class="section-subtitle" style="margin-bottom: 14px;">
            Real-time proportional contribution to the 0–100 suitability index
          </p>

          <!-- Stacked Weight Bar -->
          <div class="weight-stack-bar" role="img" aria-label="Weight contribution bar">
            <div
              v-for="factor in factors"
              :key="factor.key"
              class="stack-segment"
              :style="{
                width: `${Math.min(100, store.weights[factor.key] * 100)}%`,
                background: factor.color
              }"
              :title="`${factor.label}: ${(store.weights[factor.key] * 100).toFixed(0)}%`"
            ></div>
          </div>

          <div class="formula-code">
            <span class="formula-prefix">Suitability =</span>
            <div class="formula-lines">
              <div v-for="(factor, idx) in factors" :key="factor.key" class="formula-line">
                <span class="f-weight" :style="{ color: factor.color }">
                  {{ store.weights[factor.key].toFixed(2) }}
                </span>
                <span>× {{ factor.label }}</span>
                <span v-if="idx < factors.length - 1" class="f-op">+</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Factor Reference Ranges -->
        <div class="card">
          <h2 class="section-title" style="margin-bottom: 12px;">Factor Scoring Reference</h2>
          <div class="ref-table-wrap">
            <table class="ref-table">
              <thead>
                <tr>
                  <th>Factor</th>
                  <th>Optimal (100)</th>
                  <th>Unsuitable (0)</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in referenceRows" :key="row.factor">
                  <td class="ref-factor">{{ row.factor }}</td>
                  <td class="ref-good">{{ row.optimal }}</td>
                  <td class="ref-bad">{{ row.unsuitable }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- Post-Analysis Results Section -->
    <section v-if="lastResult || store.statistics" class="results-section">
      <div class="section-header" style="margin-bottom: 16px;">
        <div>
          <h2 class="section-title" style="font-size: 1.125rem;">
            {{ lastResult ? 'Updated Analysis Results' : 'Current Analysis Snapshot' }}
          </h2>
          <p class="section-subtitle">
            {{ lastResult ? lastResult.message : 'Live distribution across all scored sites' }}
          </p>
        </div>
        <div v-if="store.statistics?.avg_total_score != null" class="avg-badge">
          <span>Average Score:</span>
          <strong>{{ store.statistics.avg_total_score.toFixed(1) }} / 100</strong>
        </div>
      </div>

      <div class="results-grid">
        <!-- Updated Distribution -->
        <div class="card">
          <h3 class="section-title" style="margin-bottom: 14px;">Score Distribution</h3>
          <DistributionChart
            v-if="store.statistics?.score_distribution"
            :data="store.statistics.score_distribution"
            :avg-score="store.statistics.avg_total_score"
          />
        </div>

        <!-- Top Recommended Sites Bar Chart -->
        <div class="card">
          <h3 class="section-title" style="margin-bottom: 14px;">Top 10 Recommended Sites</h3>
          <TopSitesBarChart v-if="store.allSitesCache.length" :sites="store.allSitesCache" />
        </div>
      </div>

      <!-- Site Score Changes (Shown after recalculation) -->
      <div v-if="changedSites.length" class="card" style="margin-top: 20px;">
        <h3 class="section-title">Site Score Changes</h3>
        <p class="section-subtitle" style="margin-bottom: 14px;">
          Largest score shifts compared to previous weight configuration
        </p>
        <div class="table-wrap">
          <table class="changes-table">
            <thead>
              <tr>
                <th>Site Name</th>
                <th>Land Type</th>
                <th>Previous Score</th>
                <th>New Score</th>
                <th>Change</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in changedSites"
                :key="item.site_id"
                class="table-row"
                @click="$router.push(`/sites/${item.site_id}`)"
              >
                <td style="font-weight: 600;">{{ item.site_name }}</td>
                <td style="color: var(--text-secondary);">{{ item.land_type }}</td>
                <td>{{ item.prev.toFixed(2) }}</td>
                <td style="font-weight: 700;">{{ item.curr.toFixed(2) }}</td>
                <td>
                  <span :class="['delta-pill', item.delta > 0 ? 'up' : 'down']">
                    {{ item.delta > 0 ? `+${item.delta.toFixed(2)}` : item.delta.toFixed(2) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  Sun, Maximize, Zap, Mountain, Route, Play, RotateCcw,
  CheckCircle2, AlertTriangle, AlertCircle
} from 'lucide-vue-next'
import { useSitesStore } from '@/stores/sites'
import DistributionChart from '@/components/charts/DistributionChart.vue'
import TopSitesBarChart from '@/components/charts/TopSitesBarChart.vue'

const store = useSitesStore()
const lastResult = ref(null)

const factors = [
  { key: 'solar', label: 'Solar Irradiance', icon: Sun, color: '#F59E0B', description: 'Average daily solar irradiance (kWh/m²/day)' },
  { key: 'area', label: 'Land Area', icon: Maximize, color: '#38BDF8', description: 'Available contiguous land area (m²)' },
  { key: 'grid', label: 'Grid Proximity', icon: Zap, color: '#A855F7', description: 'Distance to nearest power grid connection (km)' },
  { key: 'slope', label: 'Terrain Slope', icon: Mountain, color: '#22C55E', description: 'Terrain inclination in degrees (flatter is better)' },
  { key: 'infrastructure', label: 'Road Access', icon: Route, color: '#EAB308', description: 'Proximity to existing road infrastructure (km)' },
]

const presets = [
  { id: 'default', label: 'Default', weights: { solar: 0.35, area: 0.25, grid: 0.20, slope: 0.15, infrastructure: 0.05 } },
  { id: 'solar', label: 'Solar Priority', weights: { solar: 0.50, area: 0.20, grid: 0.15, slope: 0.10, infrastructure: 0.05 } },
  { id: 'grid', label: 'Grid Priority', weights: { solar: 0.25, area: 0.20, grid: 0.35, slope: 0.15, infrastructure: 0.05 } },
  { id: 'area', label: 'Area Priority', weights: { solar: 0.25, area: 0.40, grid: 0.20, slope: 0.10, infrastructure: 0.05 } },
]

const referenceRows = [
  { factor: 'Solar Irradiance', optimal: '≥ 5.5 kWh/m²/day', unsuitable: '< 3.0 kWh/m²/day' },
  { factor: 'Land Area', optimal: '≥ 50,000 m²', unsuitable: '< 5,000 m²' },
  { factor: 'Grid Distance', optimal: '≤ 1.0 km', unsuitable: '≥ 20.0 km' },
  { factor: 'Terrain Slope', optimal: '0° – 5°', unsuitable: '> 20°' },
  { factor: 'Road Access', optimal: '≤ 0.5 km', unsuitable: '≥ 5.0 km' },
]

const changedSites = computed(() => {
  const deltas = store.scoreDeltas
  const prevs = store.previousScores
  if (!Object.keys(deltas).length) return []

  return store.allSitesCache
    .filter(s => deltas[s.site_id] !== undefined && Math.abs(deltas[s.site_id]) >= 0.05)
    .map(s => ({
      site_id: s.site_id,
      site_name: s.site_name,
      land_type: s.land_type,
      prev: prevs[s.site_id],
      curr: s.total_suitability_score,
      delta: deltas[s.site_id],
    }))
    .sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta))
    .slice(0, 10)
})

function applyPreset(w) {
  Object.assign(store.weights, w)
}

function handleReset() {
  store.resetWeights()
}

async function handleRunAnalysis() {
  const res = await store.triggerAnalysis()
  if (res) {
    lastResult.value = res
  }
}

onMounted(async () => {
  if (!store.allSitesCache.length) await store.fetchSites()
  if (!store.statistics) await store.fetchStatistics()
})
</script>

<style scoped>
.analyze-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
  min-width: 0;
}

.analyze-page .card {
  min-width: 0;
  overflow: hidden;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 14px;
}

.page-title { font-size: 1.5rem; font-weight: 700; }
.page-subtitle { font-size: 0.875rem; color: var(--text-secondary); margin-top: 4px; }

.analyze-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  gap: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 20px;
}

.section-title { font-size: 1rem; font-weight: 600; }
.section-subtitle { font-size: 0.8125rem; color: var(--text-secondary); margin-top: 2px; }

.total-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border-radius: var(--radius-full);
  font-size: 0.8125rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.total-pill.valid {
  background: rgba(34, 197, 94, 0.14);
  color: var(--score-excellent);
  border: 1px solid rgba(34, 197, 94, 0.3);
}
.total-pill.invalid {
  background: rgba(239, 68, 68, 0.14);
  color: var(--score-very-poor);
  border: 1px solid rgba(239, 68, 68, 0.3);
}

.sliders-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.slider-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.slider-label-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}

.slider-label { font-size: 0.875rem; font-weight: 500; }
.slider-pct { font-size: 0.9375rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.slider-hint { font-size: 0.75rem; color: var(--text-muted); margin-top: 5px; }

.presets-box {
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px solid var(--border-subtle);
}

.presets-label {
  display: block;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
  margin-bottom: 10px;
}

.presets-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.action-row {
  display: flex;
  gap: 10px;
  margin-top: 20px;
}

/* Right Column */
.right-column {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.weight-stack-bar {
  display: flex;
  height: 12px;
  border-radius: var(--radius-full);
  overflow: hidden;
  background: var(--bg-input);
  margin-bottom: 16px;
  gap: 2px;
}

.stack-segment {
  height: 100%;
  transition: width var(--transition-base);
}

.formula-code {
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 14px 16px;
  font-family: var(--font-mono);
  font-size: 0.8125rem;
}

.formula-prefix { color: var(--text-secondary); font-weight: 600; }
.formula-lines { display: flex; flex-direction: column; gap: 4px; margin-top: 8px; padding-left: 12px; }
.formula-line { display: flex; gap: 8px; }
.f-weight { font-weight: 700; }
.f-op { color: var(--text-muted); }

/* Reference Table */
.ref-table-wrap { overflow-x: auto; }
.ref-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8125rem;
}
.ref-table th {
  text-align: left;
  padding: 8px 10px;
  font-size: 0.6875rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-muted);
  border-bottom: 1px solid var(--border-subtle);
}
.ref-table td {
  padding: 9px 10px;
  border-bottom: 1px solid var(--row-divider);
}
.ref-table tr:last-child td { border-bottom: none; }
.ref-factor { font-weight: 500; color: var(--text-primary); }
.ref-good { color: var(--score-excellent); font-weight: 500; }
.ref-bad { color: var(--score-very-poor); font-weight: 500; }

/* Post-Analysis Results */
.results-section {
  padding-top: 8px;
}

.avg-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-full);
  font-size: 0.8125rem;
  color: var(--text-secondary);
}
.avg-badge strong { color: var(--accent-data); font-size: 0.9375rem; }

.results-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.35fr);
  gap: 20px;
}

.table-wrap { overflow-x: auto; }
.changes-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
}
.changes-table th {
  text-align: left;
  padding: 10px 12px;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
  border-bottom: 1px solid var(--border-subtle);
}
.changes-table td {
  padding: 11px 12px;
  border-bottom: 1px solid var(--row-divider);
}
.table-row { cursor: pointer; }
.table-row:hover { background: var(--bg-elevated); }

.delta-pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  font-size: 0.75rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.delta-pill.up { background: rgba(34, 197, 94, 0.14); color: var(--score-excellent); }
.delta-pill.down { background: rgba(239, 68, 68, 0.14); color: var(--score-very-poor); }

@media (max-width: 1023px) {
  .analyze-grid, .results-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 767px) {
  .page-title { font-size: 1.25rem; }
  .analyze-page .card { padding: 16px; }
  .presets-row .btn { min-height: 38px; }
}
</style>
