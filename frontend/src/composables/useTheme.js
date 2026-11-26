/**
 * Centralized Theme Provider Composable
 * ------------------------------------
 * Light Mode is the default for first-time visitors (regardless of OS preference).
 * Persists user preference in localStorage under 'solar_theme'.
 * Syncs <html data-theme="light|dark"> and provides reactive Chart.js tokens.
 */
import { ref, computed } from 'vue'

const STORAGE_KEY = 'solar_theme'

function getInitialTheme() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    return saved === 'dark' ? 'dark' : 'light'
  } catch {
    return 'light'
  }
}

const theme = ref(getInitialTheme())

// Ensure DOM attribute matches immediately
if (typeof document !== 'undefined') {
  document.documentElement.setAttribute('data-theme', theme.value)
}

export function useTheme() {
  const isDark = computed(() => theme.value === 'dark')

  function setTheme(next) {
    const valid = next === 'dark' ? 'dark' : 'light'
    theme.value = valid
    if (typeof document !== 'undefined') {
      document.documentElement.setAttribute('data-theme', valid)
    }
    try {
      localStorage.setItem(STORAGE_KEY, valid)
    } catch {
      // Ignore storage errors in restricted environments
    }
  }

  function toggleTheme() {
    setTheme(theme.value === 'dark' ? 'light' : 'dark')
  }

  // Theme-aware Chart.js palette
  const chartPalette = computed(() => {
    if (isDark.value) {
      return {
        textPrimary: '#F1F5F9',
        textSecondary: '#94A3B8',
        textMuted: '#64748B',
        gridColor: 'rgba(43, 59, 80, 0.55)',
        tooltipBg: '#0E1728',
        tooltipBorder: '#2B3B50',
        tooltipTitle: '#F1F5F9',
        tooltipBody: '#94A3B8',
        donutBorder: '#172437',
        pointBorder: '#0B1220',
        excellent: '#22C55E',
        good: '#84CC16',
        fair: '#EAB308',
        poor: '#F97316',
        veryPoor: '#EF4444',
        primaryAccent: '#38BDF8',
        secondaryAccent: '#0EA5E9',
        solarAccent: '#F59E0B',
      }
    }
    return {
      textPrimary: '#14233B',
      textSecondary: '#64748B',
      textMuted: '#94A3B8',
      gridColor: '#E2E8F0',
      tooltipBg: '#FFFFFF',
      tooltipBorder: '#DCE5F0',
      tooltipTitle: '#14233B',
      tooltipBody: '#64748B',
      donutBorder: '#FFFFFF',
      pointBorder: '#FFFFFF',
      excellent: '#16A34A',
      good: '#65A30D',
      fair: '#EAB308',
      poor: '#F97316',
      veryPoor: '#EF4444',
      primaryAccent: '#2563EB',
      secondaryAccent: '#0EA5E9',
      solarAccent: '#F59E0B',
    }
  })

  function getTooltipOptions(extra = {}) {
    const p = chartPalette.value
    return {
      backgroundColor: p.tooltipBg,
      borderColor: p.tooltipBorder,
      borderWidth: 1,
      titleColor: p.tooltipTitle,
      bodyColor: p.tooltipBody,
      padding: 10,
      cornerRadius: 8,
      ...extra,
    }
  }

  return {
    theme,
    isDark,
    setTheme,
    toggleTheme,
    chartPalette,
    getTooltipOptions,
  }
}
