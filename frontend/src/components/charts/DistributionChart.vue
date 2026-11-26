<template>
  <div class="dist-layout">
    <div class="donut-wrap">
      <Doughnut :data="chartData" :options="chartOptions" />
      <div class="donut-center">
        <span class="center-value">{{ centerValue }}</span>
        <span class="center-label">{{ centerLabel }}</span>
      </div>
    </div>

    <div class="dist-legend">
      <div v-for="item in rows" :key="item.label" class="legend-row">
        <div class="legend-left">
          <span class="legend-dot" :style="{ background: item.color }"></span>
          <span class="legend-name">{{ item.label }}</span>
        </div>
        <div class="legend-right">
          <span class="legend-count">{{ item.count }}</span>
          <span class="legend-pct">({{ item.pct }}%)</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Doughnut } from 'vue-chartjs'
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js'
import { useTheme } from '@/composables/useTheme'

ChartJS.register(ArcElement, Tooltip, Legend)

const { chartPalette, getTooltipOptions } = useTheme()

const props = defineProps({
  data: { type: Object, required: true },
  avgScore: { type: Number, default: null },
  totalSites: { type: Number, default: null },
})

const total = computed(() =>
  (props.data.excellent || 0) +
  (props.data.good || 0) +
  (props.data.fair || 0) +
  (props.data.poor || 0) +
  (props.data.very_poor || 0)
)

const centerValue = computed(() =>
  props.avgScore !== null && props.avgScore !== undefined
    ? props.avgScore.toFixed(1)
    : (props.totalSites ?? total.value)
)

const centerLabel = computed(() =>
  props.avgScore !== null && props.avgScore !== undefined ? 'Avg Score' : 'Total Sites'
)

const rows = computed(() => {
  const t = total.value || 1
  const p = chartPalette.value
  const defs = [
    { label: 'Excellent', range: '80–100', count: props.data.excellent || 0, color: p.excellent },
    { label: 'Good',      range: '60–79',  count: props.data.good || 0,      color: p.good },
    { label: 'Fair',      range: '40–59',  count: props.data.fair || 0,      color: p.fair },
    { label: 'Poor',      range: '20–39',  count: props.data.poor || 0,      color: p.poor },
    { label: 'Very Poor', range: '0–19',   count: props.data.very_poor || 0, color: p.veryPoor },
  ]
  return defs.map(d => ({ ...d, pct: ((d.count / t) * 100).toFixed(0) }))
})

const chartData = computed(() => ({
  labels: rows.value.map(r => `${r.label} (${r.range})`),
  datasets: [{
    data: rows.value.map(r => r.count),
    backgroundColor: rows.value.map(r => r.color),
    borderColor: chartPalette.value.donutBorder,
    borderWidth: 2,
    hoverOffset: 4,
  }]
}))

const chartOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: true,
  cutout: '72%',
  plugins: {
    legend: { display: false },
    tooltip: getTooltipOptions({
      callbacks: {
        label: (ctx) => {
          const t = total.value || 1
          const pct = ((ctx.parsed / t) * 100).toFixed(1)
          return ` ${ctx.parsed} sites (${pct}%)`
        }
      }
    })
  }
}))
</script>

<style scoped>
.dist-layout {
  display: flex;
  align-items: center;
  gap: 20px;
}

.donut-wrap {
  position: relative;
  width: 168px;
  height: 168px;
  flex-shrink: 0;
}

.donut-center {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.center-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}

.center-label {
  font-size: 0.6875rem;
  font-weight: 500;
  color: var(--text-secondary);
  margin-top: 2px;
}

.dist-legend {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.legend-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.8125rem;
}

.legend-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.legend-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  flex-shrink: 0;
}

.legend-name { color: var(--text-secondary); }

.legend-right {
  display: flex;
  align-items: center;
  gap: 4px;
  font-variant-numeric: tabular-nums;
}

.legend-count { font-weight: 600; color: var(--text-primary); }
.legend-pct { color: var(--text-muted); font-size: 0.75rem; }

@media (max-width: 520px) {
  .dist-layout {
    flex-direction: column;
    align-items: center;
    gap: 14px;
  }
  .donut-wrap {
    width: 152px;
    height: 152px;
  }
  .dist-legend {
    width: 100%;
  }
}
</style>
