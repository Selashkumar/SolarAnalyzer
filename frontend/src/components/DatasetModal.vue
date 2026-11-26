<template>
  <Teleport to="body">
    <div v-if="open" class="modal-backdrop" @click.self="$emit('close')">
      <div class="modal-dialog card" role="dialog" aria-modal="true" aria-labelledby="dataset-modal-title">
        <div class="modal-header">
          <div class="modal-title-wrap">
            <Database :size="20" class="modal-icon" />
            <div>
              <h2 id="dataset-modal-title" class="modal-title">Spatial Dataset Manager</h2>
              <p class="modal-subtitle">Upload CSV/GeoJSON datasets or inspect active MySQL records</p>
            </div>
          </div>
          <button class="btn btn-ghost btn-sm" @click="$emit('close')" aria-label="Close modal">
            <X :size="18" />
          </button>
        </div>

        <div class="modal-body">
          <!-- Active Dataset Summary -->
          <div class="active-dataset-box">
            <div class="dataset-row">
              <span class="dataset-label">Active Backend Table</span>
              <span class="dataset-value mono">MySQL → solar_site_analyzer.sites</span>
            </div>
            <div class="dataset-row">
              <span class="dataset-label">Loaded Records</span>
              <span class="dataset-value">{{ store.allSitesCache.length || store.totalSites }} sites</span>
            </div>
            <div class="dataset-row">
              <span class="dataset-label">Supported Formats</span>
              <span class="dataset-value">.csv, .json, .geojson (max 5 MB)</span>
            </div>
          </div>

          <!-- File Upload Zone -->
          <div class="upload-zone" @dragover.prevent @drop.prevent="onDrop">
            <Upload :size="24" class="upload-icon" />
            <p class="upload-title">Upload Spatial Dataset</p>
            <p class="upload-hint">
              Select a CSV or GeoJSON file with required fields (`site_name`, `latitude`, `longitude`, `area_sqm`, `solar_irradiance_kwh`, `grid_distance_km`, `slope_degrees`, `road_distance_km`). Duplicates are automatically skipped.
            </p>
            <label class="btn btn-primary btn-sm" style="margin-top: 8px; cursor: pointer;">
              <FileSpreadsheet :size="15" />
              <span>{{ uploading ? 'Uploading...' : 'Select & Upload File' }}</span>
              <input type="file" accept=".csv,.json,.geojson" class="sr-only" :disabled="uploading" @change="onFileSelect" />
            </label>
          </div>

          <!-- Upload Result -->
          <div v-if="uploadStatus" :class="['alert', uploadStatus.ok ? 'alert-success' : 'alert-error']">
            <component :is="uploadStatus.ok ? CheckCircle2 : AlertCircle" :size="18" />
            <div>
              <strong>{{ uploadStatus.fileName }}</strong> — {{ uploadStatus.message }}
            </div>
          </div>
        </div>

        <div class="modal-footer">
          <button class="btn btn-secondary btn-sm" @click="store.downloadExport('csv')">
            <Download :size="15" />
            Download Current CSV
          </button>
          <button class="btn btn-secondary btn-sm" @click="recalculateAndClose" :disabled="store.analyzing">
            <Play :size="15" />
            {{ store.analyzing ? 'Recalculating...' : 'Recalculate Scores' }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref } from 'vue'
import { Database, Upload, FileSpreadsheet, CheckCircle2, AlertCircle, Download, Play, X } from 'lucide-vue-next'
import { useSitesStore } from '@/stores/sites'

defineProps({
  open: { type: Boolean, default: false }
})

const emit = defineEmits(['close'])
const store = useSitesStore()
const uploading = ref(false)
const uploadStatus = ref(null)

async function handleFile(file) {
  if (!file) return
  uploading.value = true
  uploadStatus.value = null
  const result = await store.uploadDatasetFile(file)
  uploading.value = false
  if (result) {
    uploadStatus.value = {
      ok: true,
      fileName: file.name,
      message: result.message,
    }
  } else {
    uploadStatus.value = {
      ok: false,
      fileName: file.name,
      message: store.error || 'Upload failed.',
    }
  }
}

function onFileSelect(event) {
  const file = event.target.files?.[0]
  handleFile(file)
  event.target.value = ''
}

function onDrop(event) {
  const file = event.dataTransfer?.files?.[0]
  handleFile(file)
}

async function recalculateAndClose() {
  await store.triggerAnalysis()
  emit('close')
}
</script>

<style scoped>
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
  max-width: 540px;
  padding: 0;
  overflow: hidden;
  box-shadow: var(--shadow-lg);
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border-subtle);
}

.modal-title-wrap {
  display: flex;
  align-items: center;
  gap: 12px;
}

.modal-icon { color: var(--accent-data); }
.modal-title { font-size: 1.0625rem; font-weight: 600; }
.modal-subtitle { font-size: 0.8125rem; color: var(--text-secondary); margin-top: 2px; }

.modal-body {
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.active-dataset-box {
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.dataset-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.8125rem;
}

.dataset-label { color: var(--text-secondary); }
.dataset-value { color: var(--text-primary); font-weight: 500; }
.mono { font-family: var(--font-mono); font-size: 0.75rem; }

.upload-zone {
  border: 1.5px dashed var(--border-strong);
  border-radius: var(--radius-lg);
  padding: 24px 16px;
  text-align: center;
  background: var(--surface-secondary);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.upload-icon { color: var(--accent-solar); margin-bottom: 4px; }
.upload-title { font-size: 0.9375rem; font-weight: 600; }
.upload-hint { font-size: 0.8125rem; color: var(--text-secondary); max-width: 420px; }

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 16px 24px;
  border-top: 1px solid var(--border-subtle);
  background: var(--bg-sidebar);
}
</style>
