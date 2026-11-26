<template>
  <div class="chart-box">
    <Bar :data="chartData" :options="chartOptions" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip } from 'chart.js'
import { useTheme } from '@/composables/useTheme'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip)

const { chartPalette, getTooltipOptions } = useTheme()

const props = defineProps({
  sites: { type: Array, required: true }
})

function colorForScore(score) {
  const p = chartPalette.value
  if (score >= 80) return p.excellent
  if (score >= 60) return p.good
  if (score >= 40) return p.fair
  if (score >= 20) return p.poor
  return p.veryPoor
}

const topTen = computed(() =>
  [...props.sites]
    .filter(s => s.total_suitability_score !== null)
    .sort((a, b) => (b.total_suitability_score || 0) - (a.total_suitability_score || 0))
    .slice(0, 10)
)

const chartData = computed(() => ({
  labels: topTen.value.map(s => s.site_name.length > 22 ? s.site_name.slice(0, 20) + '…' : s.site_name),
  datasets: [{
    label: 'Suitability Score',
    data: topTen.value.map(s => s.total_suitability_score),
    backgroundColor: topTen.value.map(s => colorForScore(s.total_suitability_score)),
    borderRadius: 5,
    barThickness: 14,
  }]
}))

const chartOptions = computed(() => {
  const p = chartPalette.value
  return {
    indexAxis: 'y',
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      x: {
        beginAtZero: true,
        max: 100,
        title: {
          display: true,
          text: 'Suitability Score (0–100)',
          color: p.textSecondary,
          font: { size: 11 },
        },
        grid: { color: p.gridColor },
        ticks: { color: p.textSecondary, font: { size: 11 } },
      },
      y: {
        grid: { display: false },
        ticks: { color: p.textPrimary, font: { size: 11 } },
      }
    },
    plugins: {
      legend: { display: false },
      tooltip: getTooltipOptions({
        callbacks: {
          label: (ctx) => ` Score: ${Number(ctx.parsed.x).toFixed(1)} / 100`
        }
      })
    }
  }
})
</script>

<style scoped>
.chart-box {
  position: relative;
  height: 270px;
  width: 100%;
}
</style>
