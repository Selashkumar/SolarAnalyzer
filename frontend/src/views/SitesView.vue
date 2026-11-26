<template>
  <div class="sites-page">
    <!-- Header -->
    <div class="page-header">
      <div>
        <div class="title-row">
          <h1 class="page-title">All Candidate Sites</h1>
          <span class="site-count-pill">{{ filteredAndSorted.length }} sites</span>
        </div>
        <p class="page-subtitle">
          Explore, filter, compare, and export Tamil Nadu solar site assessments
        </p>
      </div>
      <div class="header-actions">
        <button
          class="btn btn-secondary btn-sm mobile-filter-toggle"
          @click="mobileFiltersOpen = !mobileFiltersOpen"
        >
          <SlidersHorizontal :size="15" />
          <span>{{ mobileFiltersOpen ? 'Hide Filters' : 'Filters' }}</span>
          <span v-if="activeFilterCount > 0" class="filter-count-dot">{{ activeFilterCount }}</span>
        </button>
        <button
          v-if="compareIds.length >= 2"
          class="btn btn-accent btn-sm"
          @click="showCompareModal = true"
        >
          <GitCompare :size="15" />
          <span>Compare ({{ compareIds.length }})</span>
        </button>
        <button class="btn btn-secondary btn-sm" @click="store.downloadExport('csv', store.filters.minScore)">
          <Download :size="15" />
          <span>Export CSV</span>
        </button>
        <button class="btn btn-secondary btn-sm" @click="store.downloadExport('json', store.filters.minScore)">
          <FileJson :size="15" />
          <span>Export JSON</span>
        </button>
      </div>
    </div>

    <!-- Filter Toolbar (collapsible on mobile) -->
    <div :class="['card filter-card', { 'mobile-collapsed': !mobileFiltersOpen }]">
      <div class="filter-grid">
        <div class="form-group search-col">
          <label class="form-label">Search Site Name</label>
          <div class="input-icon-wrap">
            <Search :size="15" class="input-icon" />
            <input
              v-model="searchQuery"
              type="text"
              class="form-input with-icon"
              placeholder="Search by site name..."
            />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">Min Score</label>
          <input v-model.number="store.filters.minScore" type="number" class="form-input" placeholder="0" min="0" max="100" @change="applyBackendFilters" />
        </div>

        <div class="form-group">
          <label class="form-label">Max Score</label>
          <input v-model.number="store.filters.maxScore" type="number" class="form-input" placeholder="100" min="0" max="100" @change="applyBackendFilters" />
        </div>

        <div class="form-group">
          <label class="form-label">Land Type</label>
          <select v-model="store.filters.landType" class="form-select" @change="applyBackendFilters">
            <option value="">All Land Types</option>
            <option v-for="type in store.landTypes" :key="type" :value="type">{{ type }}</option>
          </select>
        </div>

        <div class="form-group">
          <label class="form-label">Sort By</label>
          <div class="sort-pair">
            <select v-model="sortKey" class="form-select">
              <option value="total_suitability_score">Suitability Score</option>
              <option value="solar_irradiance_kwh">Solar Irradiance</option>
              <option value="area_sqm">Land Area</option>
              <option value="grid_distance_km">Grid Distance</option>
            </select>
            <button
              class="btn btn-secondary btn-sm"
              @click="sortDir = sortDir === 'desc' ? 'asc' : 'desc'"
              :title="sortDir === 'desc' ? 'Descending' : 'Ascending'"
              aria-label="Toggle sort order"
            >
              <ArrowDownUp :size="14" />
            </button>
          </div>
        </div>

        <div class="form-group reset-col">
          <label class="form-label">&nbsp;</label>
          <button class="btn btn-secondary" @click="resetAll">
            <RotateCcw :size="14" />
            <span>Reset</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Loading Skeleton -->
    <div v-if="store.loading && !store.sites.length" class="card">
      <div v-for="n in 6" :key="n" class="skeleton" style="height: 44px; margin-bottom: 10px;"></div>
    </div>

    <!-- Empty State -->
    <div v-else-if="filteredAndSorted.length === 0" class="card empty-state">
      <SearchX :size="32" />
      <h3>No matching sites found</h3>
      <p>Try adjusting your score range, land type, or search query.</p>
      <button class="btn btn-primary btn-sm" @click="resetAll">Reset Filters</button>
    </div>

    <!-- Desktop Table + Mobile Cards -->
    <template v-else>
      <div class="card table-card desktop-only">
        <div class="table-wrap">
          <table class="sites-table">
            <thead>
              <tr>
                <th style="width: 44px;">Cmp</th>
                <th style="width: 60px;">Rank</th>
                <th>Site Name</th>
                <th style="width: 190px;">Suitability Score</th>
                <th>Category</th>
                <th>Solar Irradiance</th>
                <th>Land Area</th>
                <th>Grid Distance</th>
                <th>Land Type</th>
                <th style="text-align: right;">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(site, idx) in paginatedSites"
                :key="site.site_id"
                class="table-row"
                @click="$router.push(`/sites/${site.site_id}`)"
              >
                <td @click.stop>
                  <input
                    type="checkbox"
                    :checked="compareIds.includes(site.site_id)"
                    :disabled="!compareIds.includes(site.site_id) && compareIds.length >= 4"
                    @change="toggleCompare(site.site_id)"
                    aria-label="Select site for comparison"
                  />
                </td>
                <td class="rank-cell">#{{ (currentPage - 1) * pageSize + idx + 1 }}</td>
                <td>
                  <div class="site-name">{{ site.site_name }}</div>
                  <div class="site-region">{{ site.region }}</div>
                </td>
                <td>
                  <div class="score-bar-cell">
                    <div class="bar-track">
                      <div
                        class="bar-fill"
                        :style="{ width: `${site.total_suitability_score || 0}%`, background: scoreColor(site.total_suitability_score) }"
                      ></div>
                    </div>
                    <span class="bar-num" :style="{ color: scoreColor(site.total_suitability_score) }">
                      {{ site.total_suitability_score?.toFixed(1) ?? '—' }}
                    </span>
                  </div>
                </td>
                <td>
                  <span :class="['score-badge', badgeClass(site.score_category)]">
                    {{ site.score_category || 'Unscored' }}
                  </span>
                </td>
                <td class="num-cell">{{ site.solar_irradiance_kwh }} kWh/m²</td>
                <td class="num-cell">{{ site.area_sqm?.toLocaleString() }} m²</td>
                <td class="num-cell">{{ site.grid_distance_km }} km</td>
                <td class="muted-cell">{{ site.land_type }}</td>
                <td style="text-align: right;" @click.stop>
                  <router-link :to="`/sites/${site.site_id}`" class="btn btn-secondary btn-sm">
                    <span>Details</span>
                    <ArrowRight :size="13" />
                  </router-link>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Pagination Footer -->
        <div class="pagination-bar">
          <div class="page-info">
            Showing {{ (currentPage - 1) * pageSize + 1 }}–{{ Math.min(currentPage * pageSize, filteredAndSorted.length) }}
            of {{ filteredAndSorted.length }} sites
          </div>
          <div class="page-controls">
            <select v-model.number="pageSize" class="form-select page-size-select" aria-label="Rows per page">
              <option :value="10">10 / page</option>
              <option :value="25">25 / page</option>
              <option :value="50">50 / page</option>
            </select>
            <button class="btn btn-secondary btn-sm" :disabled="currentPage === 1" @click="currentPage--">
              <ChevronLeft :size="15" />
            </button>
            <span class="page-num">Page {{ currentPage }} of {{ totalPages }}</span>
            <button class="btn btn-secondary btn-sm" :disabled="currentPage === totalPages" @click="currentPage++">
              <ChevronRight :size="15" />
            </button>
          </div>
        </div>
      </div>

      <!-- Mobile Cards View -->
      <div class="mobile-only mobile-cards">
        <div
          v-for="(site, idx) in paginatedSites"
          :key="site.site_id"
          class="card-compact mobile-site-card"
          @click="$router.push(`/sites/${site.site_id}`)"
        >
          <div class="msc-header">
            <div>
              <span class="msc-rank">#{{ (currentPage - 1) * pageSize + idx + 1 }}</span>
              <h3 class="msc-title">{{ site.site_name }}</h3>
              <span class="msc-sub">{{ site.land_type }} · {{ site.region }}</span>
            </div>
            <div class="msc-score-col">
              <span class="msc-score" :style="{ color: scoreColor(site.total_suitability_score) }">
                {{ site.total_suitability_score?.toFixed(1) ?? '—' }}
              </span>
              <span :class="['score-badge', badgeClass(site.score_category)]">
                {{ site.score_category }}
              </span>
            </div>
          </div>

          <div class="msc-metrics">
            <div class="msc-metric"><span>Solar</span><strong>{{ site.solar_irradiance_kwh }} kWh</strong></div>
            <div class="msc-metric"><span>Area</span><strong>{{ (site.area_sqm / 10000).toFixed(1) }} ha</strong></div>
            <div class="msc-metric"><span>Grid</span><strong>{{ site.grid_distance_km }} km</strong></div>
          </div>

          <div class="msc-footer">
            <span class="msc-action">
              View Details
              <ArrowRight :size="13" />
            </span>
          </div>
        </div>

        <!-- Mobile Pagination -->
        <div class="mobile-pagination">
          <button class="btn btn-secondary btn-sm" :disabled="currentPage === 1" @click="currentPage--">Prev</button>
          <span class="page-num">{{ currentPage }} / {{ totalPages }}</span>
          <button class="btn btn-secondary btn-sm" :disabled="currentPage === totalPages" @click="currentPage++">Next</button>
        </div>
      </div>
    </template>

    <!-- Multi-Site Comparison Modal -->
    <Teleport to="body">
      <div v-if="showCompareModal" class="modal-backdrop" @click.self="showCompareModal = false">
        <div class="modal-dialog card" role="dialog" aria-modal="true">
          <div class="modal-header">
            <div>
              <h2 class="modal-title">Multi-Site Comparison</h2>
              <p class="modal-subtitle">Normalized factor comparison across {{ comparedSites.length }} selected sites</p>
            </div>
            <button class="btn btn-ghost btn-sm" @click="showCompareModal = false" aria-label="Close comparison">
              <X :size="18" />
            </button>
          </div>
          <div style="padding: 20px;">
            <SiteComparisonChart :sites="comparedSites" />
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import {
  Search, Download, FileJson, ArrowDownUp, RotateCcw,
  ArrowRight, ChevronLeft, ChevronRight, SearchX, GitCompare, X, SlidersHorizontal
} from 'lucide-vue-next'
import { useSitesStore } from '@/stores/sites'
import { scoreColor, badgeClass } from '@/utils/scoring'
import SiteComparisonChart from '@/components/charts/SiteComparisonChart.vue'

const store = useSitesStore()

const searchQuery = ref('')
const sortKey = ref('total_suitability_score')
const sortDir = ref('desc')
const currentPage = ref(1)
const pageSize = ref(10)
const compareIds = ref([])
const showCompareModal = ref(false)
const mobileFiltersOpen = ref(false)

const activeFilterCount = computed(() => {
  let count = 0
  if (searchQuery.value.trim()) count++
  if (store.filters.minScore !== null && store.filters.minScore !== '') count++
  if (store.filters.maxScore !== null && store.filters.maxScore !== '') count++
  if (store.filters.landType) count++
  return count
})

const filteredAndSorted = computed(() => {
  let list = [...store.sites]
  if (searchQuery.value.trim()) {
    const q = searchQuery.value.toLowerCase().trim()
    list = list.filter(s =>
      s.site_name?.toLowerCase().includes(q) ||
      s.land_type?.toLowerCase().includes(q)
    )
  }

  const dir = sortDir.value === 'asc' ? 1 : -1
  list.sort((a, b) => {
    const av = a[sortKey.value] ?? 0
    const bv = b[sortKey.value] ?? 0
    return (av - bv) * dir
  })

  return list
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredAndSorted.value.length / pageSize.value)))

const paginatedSites = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredAndSorted.value.slice(start, start + pageSize.value)
})

const comparedSites = computed(() =>
  store.sites.filter(s => compareIds.value.includes(s.site_id))
)

function toggleCompare(id) {
  if (compareIds.value.includes(id)) {
    compareIds.value = compareIds.value.filter(x => x !== id)
  } else if (compareIds.value.length < 4) {
    compareIds.value.push(id)
  }
}

function applyBackendFilters() {
  currentPage.value = 1
  store.fetchSites()
}

function resetAll() {
  searchQuery.value = ''
  sortKey.value = 'total_suitability_score'
  sortDir.value = 'desc'
  currentPage.value = 1
  compareIds.value = []
  store.resetFilters()
}

watch([searchQuery, pageSize], () => {
  currentPage.value = 1
})

onMounted(() => {
  if (!store.sites.length) store.fetchSites()
})
</script>

<style scoped>
.sites-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 16px;
}

.title-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-title { font-size: 1.5rem; font-weight: 700; }

.site-count-pill {
  font-size: 0.8125rem;
  font-weight: 600;
  padding: 3px 10px;
  background: var(--primary-accent-soft);
  color: var(--primary-accent);
  border-radius: var(--radius-full);
}

.page-subtitle {
  font-size: 0.875rem;
  color: var(--text-secondary);
  margin-top: 4px;
}

.header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

/* Filter Card */
.filter-card { padding: 18px 20px; }

.filter-grid {
  display: grid;
  grid-template-columns: 2fr 1fr 1fr 1.4fr 1.6fr auto;
  gap: 12px;
  align-items: end;
}

.input-icon-wrap {
  position: relative;
}

.input-icon {
  position: absolute;
  left: 11px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-muted);
  pointer-events: none;
}

.with-icon { padding-left: 34px; }

.sort-pair {
  display: flex;
  gap: 6px;
}

/* Table */
.table-card { padding: 0; overflow: hidden; }
.table-wrap { overflow-x: auto; }

.sites-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
}

.sites-table th {
  text-align: left;
  padding: 13px 14px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
  background: var(--bg-sidebar);
  border-bottom: 1px solid var(--border-subtle);
  white-space: nowrap;
}

.sites-table td {
  padding: 13px 14px;
  border-bottom: 1px solid var(--row-divider);
  vertical-align: middle;
}

.table-row {
  cursor: pointer;
  transition: background var(--transition-fast);
}
.table-row:hover { background: var(--bg-elevated); }

.rank-cell {
  font-weight: 700;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
}

.site-name { font-weight: 600; color: var(--text-primary); }
.site-region { font-size: 0.75rem; color: var(--text-secondary); }
.num-cell { font-variant-numeric: tabular-nums; color: var(--text-primary); white-space: nowrap; }
.muted-cell { color: var(--text-secondary); }

.score-bar-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}
.bar-track {
  flex: 1;
  height: 7px;
  background: var(--bg-elevated);
  border-radius: var(--radius-full);
  overflow: hidden;
}
.bar-fill { height: 100%; border-radius: var(--radius-full); }
.bar-num { font-weight: 700; font-variant-numeric: tabular-nums; min-width: 38px; }

/* Pagination */
.pagination-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 18px;
  background: var(--bg-sidebar);
  border-top: 1px solid var(--border-subtle);
  flex-wrap: wrap;
  gap: 12px;
}

.page-info { font-size: 0.8125rem; color: var(--text-secondary); }

.page-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

.page-size-select {
  width: auto;
  padding: 5px 10px;
  font-size: 0.8125rem;
}

.page-num {
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--text-secondary);
  padding: 0 6px;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 10px;
  padding: 48px 20px;
  color: var(--text-secondary);
}
.empty-state h3 { color: var(--text-primary); }

.mobile-filter-toggle {
  display: none;
}

.filter-count-dot {
  background: var(--primary-accent);
  color: var(--primary-accent-text);
  font-size: 0.6875rem;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 999px;
}

/* Mobile */
.mobile-only { display: none; }

@media (max-width: 1120px) {
  .filter-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .search-col { grid-column: 1 / -1; }
}

@media (max-width: 767px) {
  .page-title { font-size: 1.25rem; }
  .mobile-filter-toggle { display: inline-flex; }
  .filter-card.mobile-collapsed { display: none; }
  .filter-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .reset-col { grid-column: 1 / -1; }
  .desktop-only { display: none; }
  .mobile-only { display: flex; flex-direction: column; gap: 12px; }

  .mobile-site-card {
    cursor: pointer;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .msc-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 10px;
  }

  .msc-rank { font-size: 0.75rem; font-weight: 700; color: var(--accent-solar); }
  .msc-title { font-size: 0.9375rem; font-weight: 600; margin-top: 2px; }
  .msc-sub { font-size: 0.75rem; color: var(--text-secondary); }

  .msc-score-col {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 4px;
    flex-shrink: 0;
  }
  .msc-score { font-size: 1.25rem; font-weight: 700; line-height: 1; }

  .msc-metrics {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
  }
  .msc-metric {
    background: var(--bg-input);
    padding: 8px;
    border-radius: var(--radius-sm);
    display: flex;
    flex-direction: column;
    font-size: 0.75rem;
  }
  .msc-metric span { color: var(--text-muted); font-size: 0.6875rem; }

  .msc-footer {
    display: flex;
    justify-content: flex-end;
    padding-top: 8px;
    border-top: 1px solid var(--row-divider);
  }
  .msc-action {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 0.8125rem;
    font-weight: 600;
    color: var(--primary-accent);
  }

  .mobile-pagination {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
    padding: 8px 0;
  }
  .mobile-pagination .btn {
    min-height: 40px;
    min-width: 76px;
  }
}

@media (max-width: 359px) {
  .filter-grid { grid-template-columns: minmax(0, 1fr); }
}

/* Comparison Modal */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: var(--backdrop-bg);
  backdrop-filter: blur(4px);
  z-index: 2000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}

.modal-dialog {
  width: 100%;
  max-width: 720px;
  padding: 0;
  overflow: hidden;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 20px;
  border-bottom: 1px solid var(--border-subtle);
}

.modal-title { font-size: 1.0625rem; font-weight: 600; }
.modal-subtitle { font-size: 0.8125rem; color: var(--text-secondary); margin-top: 2px; }
</style>
