<template>
  <div class="chart-box">
    <Bar :data="chartData" :options="chartOptions" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend } from 'chart.js'
import { useTheme } from '@/composables/useTheme'
import { solarScore, areaScore, gridScore, slopeScore, infraScore } from '@/utils/scoring'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

const { chartPalette, getTooltipOptions } = useTheme()

const props = defineProps({
  sites: { type: Array, required: true }
})

const chartData = computed(() => {
  const p = chartPalette.value
  const palette = [p.primaryAccent, p.solarAccent, p.excellent, '#8B5CF6']
  return {
    labels: ['Solar', 'Land Area', 'Grid Prox.', 'Slope', 'Road Access', 'Total Score'],
    datasets: props.sites.map((site, idx) => ({
      label: site.site_name,
      data: [
        Number(solarScore(site.solar_irradiance_kwh).toFixed(1)),
        Number(areaScore(site.area_sqm).toFixed(1)),
        Number(gridScore(site.grid_distance_km).toFixed(1)),
        Number(slopeScore(site.slope_degrees).toFixed(1)),
        Number(infraScore(site.road_distance_km).toFixed(1)),
        Number((site.total_suitability_score || 0).toFixed(1)),
      ],
      backgroundColor: palette[idx % palette.length],
      borderRadius: 4,
    }))
  }
})

const chartOptions = computed(() => {
  const p = chartPalette.value
  return {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      y: {
        beginAtZero: true,
        max: 100,
        title: {
          display: true,
          text: 'Score (0–100)',
          color: p.textSecondary,
          font: { size: 11 },
        },
        grid: { color: p.gridColor },
        ticks: { color: p.textSecondary, font: { size: 11 } },
      },
      x: {
        grid: { display: false },
        ticks: { color: p.textPrimary, font: { size: 11 } },
      }
    },
    plugins: {
      legend: {
        position: 'bottom',
        labels: { color: p.textPrimary, boxWidth: 12, padding: 14, font: { size: 11 } }
      },
      tooltip: getTooltipOptions()
    }
  }
})
</script>

<style scoped>
.chart-box {
  position: relative;
  height: 280px;
  width: 100%;
}
</style>
