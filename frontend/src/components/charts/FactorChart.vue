<template>
  <div class="chart-box">
    <Bar :data="chartData" :options="chartOptions" :plugins="[valueLabelPlugin]" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend } from 'chart.js'
import { useTheme } from '@/composables/useTheme'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

const { chartPalette, getTooltipOptions } = useTheme()

const props = defineProps({
  stats: { type: Object, required: true }
})

// Draw numeric score at the right end of each horizontal bar
const valueLabelPlugin = {
  id: 'horizontalValueLabels',
  afterDatasetsDraw(chart) {
    const { ctx } = chart
    const meta = chart.getDatasetMeta(0)
    if (!meta?.data) return
    ctx.save()
    ctx.font = '600 11px Inter, sans-serif'
    ctx.fillStyle = chartPalette.value.textPrimary
    ctx.textAlign = 'left'
    ctx.textBaseline = 'middle'
    meta.data.forEach((bar, index) => {
      const val = chart.data.datasets[0].data[index]
      if (val !== null && val !== undefined) {
        ctx.fillText(Number(val).toFixed(1), bar.x + 7, bar.y)
      }
    })
    ctx.restore()
  }
}

const chartData = computed(() => {
  const p = chartPalette.value
  return {
    labels: [
      'Solar Irradiance',
      'Land Area',
      'Grid Proximity',
      'Terrain Slope',
      'Road Access',
    ],
    datasets: [{
      label: 'Average Factor Score',
      data: [
        props.stats.avg_solar_score ?? 0,
        props.stats.avg_area_score ?? 0,
        props.stats.avg_grid_score ?? 0,
        props.stats.avg_slope_score ?? 0,
        props.stats.avg_infra_score ?? 0,
      ],
      backgroundColor: [p.secondaryAccent, p.excellent, '#8B5CF6', p.solarAccent, '#14B8A6'],
      borderRadius: 999,
      barThickness: 12,
    }]
  }
})

const chartOptions = computed(() => {
  const p = chartPalette.value
  return {
    indexAxis: 'y',
    responsive: true,
    maintainAspectRatio: false,
    layout: {
      padding: { right: 34 }
    },
    scales: {
      x: {
        beginAtZero: true,
        max: 100,
        grid: { color: p.gridColor },
        ticks: { color: p.textSecondary, font: { size: 11 }, stepSize: 20 },
      },
      y: {
        grid: { display: false },
        ticks: { color: p.textPrimary, font: { size: 11, weight: '500' } },
      }
    },
    plugins: {
      legend: { display: false },
      tooltip: getTooltipOptions({
        callbacks: {
          label: (ctx) => ` Avg Score: ${Number(ctx.parsed.x).toFixed(1)} / 100`
        }
      })
    }
  }
})
</script>

<style scoped>
.chart-box {
  position: relative;
  height: 205px;
  width: 100%;
}
</style>
