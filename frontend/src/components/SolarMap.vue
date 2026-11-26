<template>
  <div class="solar-map-wrapper" :style="{ height: height }">
    <!-- Top Floating Controls -->
    <div class="map-top-bar">
      <!-- Location Search -->
      <div v-if="showSearch" class="map-search-box">
        <Search :size="14" class="map-search-icon" />
        <input
          v-model="localSearch"
          type="text"
          class="map-search-input"
          placeholder="Jump to site..."
          aria-label="Search map sites"
        />
        <div v-if="localSearch && matchingSites.length" class="map-search-results">
          <button
            v-for="s in matchingSites"
            :key="s.site_id"
            class="map-search-option"
            @click="focusSite(s)"
          >
            <span>{{ s.site_name }}</span>
            <span class="map-search-score">{{ s.total_suitability_score?.toFixed(1) ?? '—' }}</span>
          </button>
        </div>
      </div>

      <!-- Layer Switcher -->
      <div v-if="showLayerBar" class="layer-switcher" role="group" aria-label="Map base layer">
        <button
          v-for="layer in layers"
          :key="layer.id"
          :class="['layer-btn', { active: activeLayer === layer.id }]"
          @click="setBaseLayer(layer.id)"
        >
          <component :is="layer.icon" :size="13" />
          <span>{{ layer.label }}</span>
        </button>
      </div>
    </div>

    <!-- Leaflet Map Canvas -->
    <div ref="mapEl" class="leaflet-canvas"></div>

    <!-- Right-side Map Controls (Zoom + Fit + Cluster toggle) -->
    <div class="map-controls-right">
      <button class="map-ctrl-btn" @click="zoomIn" title="Zoom in" aria-label="Zoom in">
        <Plus :size="16" />
      </button>
      <button class="map-ctrl-btn" @click="zoomOut" title="Zoom out" aria-label="Zoom out">
        <Minus :size="16" />
      </button>
      <button class="map-ctrl-btn" @click="fitAllSites" title="Fit all filtered sites" aria-label="Fit all filtered sites">
        <Maximize2 :size="15" />
      </button>
      <button
        v-if="allowCluster"
        :class="['map-ctrl-btn', { active: clusteringEnabled }]"
        @click="toggleClustering"
        title="Toggle marker clustering"
        aria-label="Toggle marker clustering"
      >
        <Layers :size="15" />
      </button>
      <button
        v-if="allowDraw"
        :class="['map-ctrl-btn', { active: drawingMode }]"
        @click="toggleDrawMode"
        title="Draw custom analysis polygon"
        aria-label="Draw custom analysis polygon"
      >
        <PenTool :size="15" />
      </button>
      <button
        v-if="allowDraw && (hasPolygon || drawPoints.length > 0)"
        class="map-ctrl-btn"
        @click="clearPolygon"
        title="Clear drawn area"
        aria-label="Clear drawn area"
      >
        <Trash2 :size="15" />
      </button>
    </div>

    <!-- Drawing Mode Hint Banner -->
    <div v-if="drawingMode" class="draw-hint-banner">
      <span>Click 3+ points on map to define area ({{ drawPoints.length }} pts)</span>
      <button v-if="drawPoints.length >= 3" class="draw-finish-btn" @click="finishPolygon">
        Finish Area
      </button>
      <button class="draw-cancel-btn" @click="clearPolygon">Cancel</button>
    </div>

    <!-- Bottom-Left Legend -->
    <div v-if="showLegend" class="map-legend">
      <div v-for="item in legendItems" :key="item.label" class="legend-chip">
        <span class="legend-dot" :style="{ background: item.color }"></span>
        <span>{{ item.label }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { Search, Plus, Minus, Maximize2, Layers, Satellite, Mountain, Map as MapIcon, PenTool, Trash2 } from 'lucide-vue-next'
import { useTheme } from '@/composables/useTheme'
import { pointInPolygon, isValidPolygon, calculateGeodesicAreaSqm } from '@/utils/geospatial'

const { isDark } = useTheme()

const props = defineProps({
  sites: { type: Array, default: () => [] },
  selectedSiteId: { type: Number, default: null },
  height: { type: String, default: '100%' },
  showSearch: { type: Boolean, default: true },
  showLegend: { type: Boolean, default: true },
  showLayerBar: { type: Boolean, default: true },
  allowCluster: { type: Boolean, default: true },
  allowDraw: { type: Boolean, default: false },
  initialLayer: { type: String, default: 'satellite' },
})

const emit = defineEmits(['select-site', 'view-details', 'polygon-selected'])

const mapEl = ref(null)
const localSearch = ref('')
const activeLayer = ref(props.initialLayer)
const clusteringEnabled = ref(false)
const drawingMode = ref(false)
const drawPoints = ref([])
const hasPolygon = ref(false)

let map = null
let currentTileLayer = null
let markersLayer = null
let drawLayer = null
let resizeObserver = null

const layers = [
  { id: 'satellite', label: 'Satellite', icon: Satellite },
  { id: 'terrain', label: 'Terrain', icon: Mountain },
  { id: 'street', label: 'Map', icon: MapIcon },
]

const tileConfigs = computed(() => ({
  satellite: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles © Esri',
  },
  terrain: {
    url: 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
    attribution: '© OpenTopoMap',
  },
  street: {
    url: isDark.value
      ? 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
      : 'https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png',
    attribution: '© OpenStreetMap © CARTO',
  },
}))

const legendItems = [
  { label: 'Excellent', color: '#22C55E' },
  { label: 'Good', color: '#84CC16' },
  { label: 'Fair', color: '#EAB308' },
  { label: 'Poor', color: '#F97316' },
  { label: 'Very Poor', color: '#EF4444' },
]

const matchingSites = computed(() => {
  const q = localSearch.value.toLowerCase().trim()
  if (!q) return []
  return props.sites.filter(s => s.site_name?.toLowerCase().includes(q)).slice(0, 6)
})

function getMarkerColor(score) {
  if (score === null || score === undefined) return '#64748B'
  if (score >= 80) return '#22C55E'
  if (score >= 60) return '#84CC16'
  if (score >= 40) return '#EAB308'
  if (score >= 20) return '#F97316'
  return '#EF4444'
}

function setBaseLayer(id) {
  activeLayer.value = id
  if (!map) return
  if (currentTileLayer) {
    map.removeLayer(currentTileLayer)
  }
  const cfg = tileConfigs.value[id] || tileConfigs.value.street
  currentTileLayer = L.tileLayer(cfg.url, {
    attribution: cfg.attribution,
    maxZoom: 18,
  }).addTo(map)
}

watch(isDark, () => {
  if (activeLayer.value === 'street') {
    setBaseLayer('street')
  }
  renderMarkers()
})

function renderMarkers() {
  if (!map || !markersLayer) return
  markersLayer.clearLayers()

  if (clusteringEnabled.value && map.getZoom() < 11) {
    // Simple spatial grid clustering at regional zoom
    const clusters = {}
    props.sites.forEach(site => {
      const lat = parseFloat(site.latitude)
      const lng = parseFloat(site.longitude)
      if (isNaN(lat) || isNaN(lng)) return
      const key = `${Math.round(lat * 8)}_${Math.round(lng * 8)}`
      if (!clusters[key]) clusters[key] = []
      clusters[key].push(site)
    })

    Object.values(clusters).forEach(group => {
      if (group.length === 1) {
        addSiteMarker(group[0])
      } else {
        const avgLat = group.reduce((s, i) => s + parseFloat(i.latitude), 0) / group.length
        const avgLng = group.reduce((s, i) => s + parseFloat(i.longitude), 0) / group.length
        const avgScore = group.reduce((s, i) => s + (i.total_suitability_score || 0), 0) / group.length
        const color = getMarkerColor(avgScore)
        const icon = L.divIcon({
          html: `<div style="width:34px;height:34px;border-radius:50%;background:${color};color:#0B1220;font-weight:700;font-size:12px;display:flex;align-items:center;justify-content:center;border:2px solid #F1F5F9;box-shadow:0 2px 8px rgba(0,0,0,0.45);">${group.length}</div>`,
          className: '',
          iconSize: [34, 34],
        })
        const clusterMarker = L.marker([avgLat, avgLng], { icon })
        clusterMarker.on('click', () => {
          map.setView([avgLat, avgLng], map.getZoom() + 2, { animate: true })
        })
        clusterMarker.bindTooltip(`${group.length} sites (Avg: ${avgScore.toFixed(1)})`, { direction: 'top' })
        markersLayer.addLayer(clusterMarker)
      }
    })
  } else {
    props.sites.forEach(addSiteMarker)
  }
}

function addSiteMarker(site) {
  const lat = parseFloat(site.latitude)
  const lng = parseFloat(site.longitude)
  if (isNaN(lat) || isNaN(lng)) return

  const isSelected = props.selectedSiteId === site.site_id
  const color = getMarkerColor(site.total_suitability_score)
  const radius = isSelected ? 12 : 8

  const marker = L.circleMarker([lat, lng], {
    radius,
    fillColor: color,
    color: isSelected ? (isDark.value ? '#F1F5F9' : '#14233B') : '#FFFFFF',
    weight: isSelected ? 3 : 2,
    opacity: 1,
    fillOpacity: 0.92,
  })

  const scoreStr = site.total_suitability_score !== null && site.total_suitability_score !== undefined
    ? site.total_suitability_score.toFixed(1)
    : 'N/A'

  const titleColor = isDark.value ? '#F1F5F9' : '#14233B'
  const subColor = isDark.value ? '#94A3B8' : '#64748B'

  const popupHtml = `
    <div style="min-width:190px;">
      <div style="font-weight:600;font-size:13px;color:${titleColor};margin-bottom:4px;">${escapeHtml(site.site_name)}</div>
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px;">
        <span style="font-size:11px;color:${subColor};">${escapeHtml(site.land_type)}</span>
        <span style="font-weight:700;font-size:12px;color:${color};">${scoreStr} / 100</span>
      </div>
      <div style="font-size:11px;color:${subColor};display:flex;justify-content:space-between;">
        <span>${site.solar_irradiance_kwh} kWh/m²</span>
        <span>${(site.area_sqm / 10000).toFixed(1)} ha</span>
        <span>${site.grid_distance_km} km grid</span>
      </div>
    </div>
  `
  marker.bindPopup(popupHtml)
  marker.on('click', (e) => {
    if (drawingMode.value) {
      marker.closePopup()
      drawPoints.value.push([e.latlng.lat, e.latlng.lng])
      renderDrawPreview()
      return
    }
    emit('select-site', site)
  })

  markersLayer.addLayer(marker)
}

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function focusSite(site) {
  localSearch.value = ''
  emit('select-site', site)
  if (map) {
    map.flyTo([parseFloat(site.latitude), parseFloat(site.longitude)], 13, {
      animate: true,
      duration: 0.7,
    })
  }
}

function fitAllSites() {
  if (!map || !props.sites.length) return
  const coords = props.sites
    .map(s => [parseFloat(s.latitude), parseFloat(s.longitude)])
    .filter(([lat, lng]) => !isNaN(lat) && !isNaN(lng))
  if (coords.length) {
    map.fitBounds(L.latLngBounds(coords), { padding: [36, 36], maxZoom: 13 })
  }
}

function zoomIn() { map?.zoomIn() }
function zoomOut() { map?.zoomOut() }

function toggleClustering() {
  clusteringEnabled.value = !clusteringEnabled.value
  renderMarkers()
}

function renderDrawPreview() {
  if (!drawLayer) return
  drawLayer.clearLayers()
  if (drawPoints.value.length === 0) return

  drawPoints.value.forEach(([lat, lng]) => {
    L.circleMarker([lat, lng], {
      radius: 5,
      fillColor: '#38BDF8',
      color: '#FFFFFF',
      weight: 2,
      fillOpacity: 1,
    }).addTo(drawLayer)
  })

  if (drawPoints.value.length >= 2) {
    L.polyline(drawPoints.value, {
      color: '#38BDF8',
      weight: 2.5,
      dashArray: '6 4',
    }).addTo(drawLayer)
  }
}

function toggleDrawMode() {
  if (drawingMode.value) {
    drawingMode.value = false
    return
  }
  clearPolygon()
  drawingMode.value = true
}

function finishPolygon() {
  if (!isValidPolygon(drawPoints.value) || !drawLayer) return
  drawingMode.value = false
  hasPolygon.value = true
  drawLayer.clearLayers()

  L.polygon(drawPoints.value, {
    color: '#2563EB',
    fillColor: '#38BDF8',
    fillOpacity: 0.18,
    weight: 2.5,
  }).addTo(drawLayer)

  const insideSites = props.sites.filter(s =>
    pointInPolygon(parseFloat(s.latitude), parseFloat(s.longitude), drawPoints.value)
  )
  const polygonAreaSqm = calculateGeodesicAreaSqm(drawPoints.value)
  emit('polygon-selected', { active: true, sites: insideSites, polygonAreaSqm })
}

function clearPolygon() {
  drawingMode.value = false
  drawPoints.value = []
  hasPolygon.value = false
  drawLayer?.clearLayers()
  emit('polygon-selected', { active: false, sites: [], polygonAreaSqm: 0 })
}

function invalidate() {
  if (map) {
    map.invalidateSize({ animate: false })
  }
}

defineExpose({ focusSite, fitAllSites, invalidate, setBaseLayer })

onMounted(async () => {
  await nextTick()
  if (!mapEl.value) return

  map = L.map(mapEl.value, {
    center: [11.02, 77.18],
    zoom: 9,
    zoomControl: false,
    preferCanvas: true,
  })

  markersLayer = L.layerGroup().addTo(map)
  drawLayer = L.layerGroup().addTo(map)
  setBaseLayer(activeLayer.value)
  renderMarkers()

  map.on('click', (e) => {
    if (!drawingMode.value) return
    drawPoints.value.push([e.latlng.lat, e.latlng.lng])
    renderDrawPreview()
  })

  map.on('zoomend', () => {
    if (clusteringEnabled.value) renderMarkers()
  })

  // Ensure Leaflet always fills container after layout transitions/resizes
  resizeObserver = new ResizeObserver(() => {
    map?.invalidateSize({ animate: false })
  })
  resizeObserver.observe(mapEl.value)

  setTimeout(() => {
    map?.invalidateSize({ animate: false })
  }, 200)
})

onUnmounted(() => {
  if (resizeObserver) resizeObserver.disconnect()
  if (map) {
    map.remove()
    map = null
  }
})

watch(() => props.sites, () => {
  renderMarkers()
}, { deep: true })

watch(() => props.selectedSiteId, (newId) => {
  renderMarkers()
  if (newId && map) {
    const found = props.sites.find(s => s.site_id === newId)
    if (found) {
      map.panTo([parseFloat(found.latitude), parseFloat(found.longitude)], { animate: true })
    }
  }
})
</script>

<style scoped>
.solar-map-wrapper {
  position: relative;
  width: 100%;
  min-height: 360px;
  border-radius: var(--radius-lg);
  overflow: hidden;
  background: var(--map-canvas-bg);
}

.leaflet-canvas {
  width: 100%;
  height: 100%;
  z-index: 1;
}

/* Top Floating Bar */
.map-top-bar {
  position: absolute;
  top: 12px;
  left: 12px;
  right: 12px;
  z-index: 450;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  pointer-events: none;
  flex-wrap: wrap;
}

.map-search-box {
  position: relative;
  width: 230px;
  pointer-events: auto;
}

.map-search-icon {
  position: absolute;
  left: 10px;
  top: 10px;
  color: var(--text-muted);
  pointer-events: none;
}

.map-search-input {
  width: 100%;
  height: 34px;
  padding: 0 10px 0 32px;
  background: var(--overlay-bg);
  backdrop-filter: blur(8px);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  color: var(--text-primary);
  font-size: 0.8125rem;
  outline: none;
  box-shadow: var(--shadow-sm);
}
.map-search-input:focus {
  border-color: var(--accent-data);
}

.map-search-results {
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  right: 0;
  background: var(--bg-card);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}

.map-search-option {
  width: 100%;
  display: flex;
  justify-content: space-between;
  padding: 8px 10px;
  background: none;
  border: none;
  border-bottom: 1px solid var(--border-subtle);
  color: var(--text-primary);
  font-size: 0.8125rem;
  cursor: pointer;
  text-align: left;
}
.map-search-option:last-child { border-bottom: none; }
.map-search-option:hover { background: var(--bg-elevated); }
.map-search-score { font-weight: 600; color: var(--accent-data); }

.layer-switcher {
  display: inline-flex;
  background: var(--overlay-bg);
  backdrop-filter: blur(8px);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 3px;
  gap: 2px;
  pointer-events: auto;
  margin-left: auto;
  box-shadow: var(--shadow-sm);
}

.layer-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 10px;
  border: none;
  border-radius: 7px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
}
.layer-btn:hover { color: var(--text-primary); }
.layer-btn.active {
  background: var(--primary-accent);
  color: var(--primary-accent-text);
  font-weight: 600;
}

/* Right Controls */
.map-controls-right {
  position: absolute;
  right: 12px;
  bottom: 32px;
  z-index: 450;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.map-ctrl-btn {
  width: 34px;
  height: 34px;
  border-radius: var(--radius-sm);
  background: var(--overlay-bg);
  backdrop-filter: blur(8px);
  border: 1px solid var(--border-color);
  color: var(--text-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
  transition: all var(--transition-fast);
}
.map-ctrl-btn:hover {
  background: var(--surface-secondary);
  border-color: var(--border-strong);
}
.map-ctrl-btn.active {
  background: var(--primary-accent);
  color: var(--primary-accent-text);
  border-color: var(--primary-accent);
}

/* Bottom-Left Legend */
.map-legend {
  position: absolute;
  left: 12px;
  bottom: 24px;
  z-index: 450;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  padding: 7px 12px;
  background: var(--overlay-bg);
  backdrop-filter: blur(8px);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
}

.legend-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 0.75rem;
  color: var(--text-primary);
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.draw-hint-banner {
  position: absolute;
  top: 54px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 460;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 12px;
  background: var(--overlay-bg);
  border: 1px solid var(--primary-accent);
  border-radius: var(--radius-full);
  font-size: 0.75rem;
  font-weight: 500;
  color: var(--text-primary);
  box-shadow: var(--shadow-md);
  white-space: nowrap;
}

.draw-finish-btn {
  border: none;
  background: var(--primary-accent);
  color: var(--primary-accent-text);
  padding: 3px 10px;
  border-radius: var(--radius-full);
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
}

.draw-cancel-btn {
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.72rem;
  cursor: pointer;
}

@media (max-width: 640px) {
  .solar-map-wrapper {
    min-height: 300px;
  }
  .map-top-bar {
    top: 8px;
    left: 8px;
    right: 8px;
    gap: 6px;
  }
  .map-search-box {
    width: 100%;
  }
  .layer-btn {
    padding: 5px 8px;
    font-size: 0.72rem;
  }
  .map-controls-right {
    right: 8px;
    bottom: 24px;
    gap: 5px;
  }
  .map-ctrl-btn {
    width: 38px;
    height: 38px;
  }
  .map-legend {
    display: none;
  }
}
</style>
