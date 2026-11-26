<template>
  <div class="stat-card card-compact">
    <div class="stat-left">
      <div class="stat-icon-wrap" :style="{ background: iconBg, color: accentColor }">
        <component :is="iconComponent" :size="20" />
      </div>
      <div class="stat-text">
        <div v-if="loading" class="skeleton" style="height: 28px; width: 72px; margin-bottom: 4px;"></div>
        <div v-else class="stat-value" :style="{ color: valueColor || 'var(--text-primary)' }">
          {{ value }}
        </div>
        <div class="stat-title">{{ title }}</div>
        <div v-if="subtitle" class="stat-subtitle">{{ subtitle }}</div>
      </div>
    </div>

    <!-- Subtle decorative sparkline matching enterprise KPI aesthetic -->
    <div class="stat-visual" aria-hidden="true">
      <svg v-if="visual === 'wave'" viewBox="0 0 80 36" class="spark-svg">
        <defs>
          <linearGradient :id="`grad-${uid}`" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" :stop-color="accentColor" stop-opacity="0.28" />
            <stop offset="100%" :stop-color="accentColor" stop-opacity="0.02" />
          </linearGradient>
        </defs>
        <path
          d="M0 30 Q18 24, 30 26 T56 14 T80 6 L80 36 L0 36 Z"
          :fill="`url(#grad-${uid})`"
        />
        <path
          d="M0 30 Q18 24, 30 26 T56 14 T80 6"
          fill="none"
          :stroke="accentColor"
          stroke-width="2"
          stroke-linecap="round"
        />
      </svg>

      <svg v-else viewBox="0 0 72 36" class="spark-svg">
        <rect x="4"  y="24" width="7" height="12" rx="2" :fill="accentColor" opacity="0.22" />
        <rect x="15" y="20" width="7" height="16" rx="2" :fill="accentColor" opacity="0.30" />
        <rect x="26" y="16" width="7" height="20" rx="2" :fill="accentColor" opacity="0.40" />
        <rect x="37" y="12" width="7" height="24" rx="2" :fill="accentColor" opacity="0.52" />
        <rect x="48" y="8"  width="7" height="28" rx="2" :fill="accentColor" opacity="0.68" />
        <rect x="59" y="4"  width="7" height="32" rx="2" :fill="accentColor" opacity="0.88" />
      </svg>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { MapPin, Star, CheckCircle2, Award, Sun, Layers, Activity } from 'lucide-vue-next'

const props = defineProps({
  title: { type: String, required: true },
  value: { type: [String, Number], default: '—' },
  icon: { type: String, default: 'layers' },
  accent: { type: String, default: 'data' },
  visual: { type: String, default: 'wave' }, // 'wave' | 'bars'
  valueColor: { type: String, default: null },
  subtitle: { type: String, default: null },
  loading: { type: Boolean, default: false },
})

const uid = Math.random().toString(36).slice(2, 8)

const iconMap = {
  map: MapPin,
  activity: Star,
  check: CheckCircle2,
  award: Award,
  sun: Sun,
  layers: Layers,
  pulse: Activity,
}

const iconComponent = computed(() => iconMap[props.icon] || Layers)

const accentColor = computed(() => {
  const map = {
    solar: '#F59E0B',
    data: '#2563EB',
    excellent: '#16A34A',
    purple: '#8B5CF6',
    good: '#65A30D',
    fair: '#EAB308',
    poor: '#F97316',
    'very-poor': '#EF4444',
  }
  return map[props.accent] || '#2563EB'
})

const iconBg = computed(() => {
  const map = {
    solar: 'rgba(245, 158, 11, 0.14)',
    data: 'rgba(37, 99, 235, 0.12)',
    excellent: 'rgba(22, 163, 74, 0.12)',
    purple: 'rgba(139, 92, 246, 0.12)',
    good: 'rgba(101, 163, 13, 0.12)',
    fair: 'rgba(234, 179, 8, 0.14)',
    poor: 'rgba(249, 115, 22, 0.12)',
    'very-poor': 'rgba(239, 68, 68, 0.12)',
  }
  return map[props.accent] || 'rgba(37, 99, 235, 0.12)'
})
</script>

<style scoped>
.stat-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 18px;
  border-radius: var(--radius-xl);
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
  overflow: hidden;
}

.stat-card:hover {
  border-color: var(--border-strong);
  box-shadow: var(--shadow-md);
}

.stat-left {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.stat-icon-wrap {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-text {
  min-width: 0;
}

.stat-value {
  font-size: 1.625rem;
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}

.stat-title {
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--text-secondary);
  margin-top: 3px;
}

.stat-subtitle {
  font-size: 0.7rem;
  color: var(--text-muted);
  margin-top: 1px;
}

.stat-visual {
  width: 72px;
  height: 36px;
  flex-shrink: 0;
  opacity: 0.9;
}

.spark-svg {
  width: 100%;
  height: 100%;
  display: block;
}

@media (max-width: 640px) {
  .stat-card {
    padding: 12px 14px;
    gap: 8px;
  }
  .stat-left {
    gap: 10px;
  }
  .stat-icon-wrap {
    width: 36px;
    height: 36px;
  }
  .stat-value {
    font-size: 1.375rem;
  }
  .stat-title {
    font-size: 0.75rem;
  }
  .stat-visual {
    display: none;
  }
}
</style>
