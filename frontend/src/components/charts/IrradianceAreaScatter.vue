<template>
  <div class="chart-box">
    <Scatter :data="chartData" :options="chartOptions" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Scatter } from 'vue-chartjs'
import { Chart as ChartJS, LinearScale, PointElement, Tooltip, Legend } from 'chart.js'
import { useTheme } from '@/composables/useTheme'

ChartJS.register(LinearScale, PointElement, Tooltip, Legend)

const { chartPalette, getTooltipOptions } = useTheme()

const props = defineProps({
  sites: { type: Array, required: true }
})

const chartData = computed(() => {
  const p = chartPalette.value
  const categories = [
    { name: 'Excellent', color: p.excellent, test: s => s >= 80 },
    { name: 'Good',      color: p.good,      test: s => s >= 60 && s < 80 },
    { name: 'Fair',      color: p.fair,      test: s => s >= 40 && s < 60 },
    { name: 'Poor',      color: p.poor,      test: s => s >= 20 && s < 40 },
    { name: 'Very Poor', color: p.veryPoor,  test: s => s < 20 },
  ]

  return {
    datasets: categories
      .map(cat => {
        const pts = props.sites
          .filter(s => s.total_suitability_score !== null && cat.test(s.total_suitability_score))
          .map(s => ({
            x: s.solar_irradiance_kwh,
            y: Number((s.area_sqm / 10000).toFixed(2)),
            siteName: s.site_name,
            score: s.total_suitability_score,
          }))
        return {
          label: cat.name,
          data: pts,
          backgroundColor: cat.color,
          borderColor: p.pointBorder,
          borderWidth: 1.5,
          pointRadius: 5.5,
          pointHoverRadius: 8,
        }
      })
      .filter(ds => ds.data.length > 0)
  }
})

const chartOptions = computed(() => {
  const p = chartPalette.value
  return {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      x: {
        title: {
          display: true,
          text: 'Solar Irradiance (kWh/m²/day)',
          color: p.textSecondary,
          font: { size: 11 },
        },
        grid: { color: p.gridColor },
        ticks: { color: p.textSecondary, font: { size: 11 } },
      },
      y: {
        title: {
          display: true,
          text: 'Land Area (hectares)',
          color: p.textSecondary,
          font: { size: 11 },
        },
        grid: { color: p.gridColor },
        ticks: { color: p.textSecondary, font: { size: 11 } },
      }
    },
    plugins: {
      legend: {
        position: 'bottom',
        labels: {
          color: p.textSecondary,
          boxWidth: 10,
          usePointStyle: true,
          padding: 12,
          font: { size: 11 },
        }
      },
      tooltip: getTooltipOptions({
        callbacks: {
          label: (ctx) => {
            const raw = ctx.raw
            return `${raw.siteName}: ${raw.x} kWh/m²/day, ${raw.y} ha (Score: ${raw.score?.toFixed(1)})`
          }
        }
      })
    }
  }
})
</script>

<style scoped>
.chart-box {
  position: relative;
  height: 245px;
  width: 100%;
}
</style>
