/**
 * Shared Suitability Scoring Helper
 * Matches backend/app/services/scoring.py formulas 1:1.
 * Thresholds are configured business rules from Scoring_Calculation_Reference.md.
 */

export const DEFAULT_WEIGHTS = {
  solar: 0.35,
  area: 0.25,
  grid: 0.20,
  slope: 0.15,
  infrastructure: 0.05,
}

export function solarScore(kwh) {
  if (kwh >= 5.5) return 100
  if (kwh < 3.0) return 0
  return ((kwh - 3.0) / 2.5) * 100
}

export function areaScore(sqm) {
  if (sqm >= 50000) return 100
  if (sqm < 5000) return 0
  return ((sqm - 5000) / 45000) * 100
}

export function gridScore(km) {
  if (km <= 1) return 100
  if (km >= 20) return 0
  return 100 - ((km - 1) / 19) * 100
}

export function slopeScore(deg) {
  if (deg <= 5) return 100
  if (deg > 20) return 0
  if (deg <= 15) return 100 - ((deg - 5) / 10) * 50
  return 50 - ((deg - 15) / 5) * 50
}

export function infraScore(km) {
  if (km <= 0.5) return 100
  if (km >= 5) return 0
  return 100 - ((km - 0.5) / 4.5) * 100
}

export function calculateSuitability(site, weights = DEFAULT_WEIGHTS) {
  const s = solarScore(Number(site.solar_irradiance_kwh))
  const a = areaScore(Number(site.area_sqm))
  const g = gridScore(Number(site.grid_distance_km))
  const sl = slopeScore(Number(site.slope_degrees))
  const inf = infraScore(Number(site.road_distance_km))
  const total =
    s * weights.solar +
    a * weights.area +
    g * weights.grid +
    sl * weights.slope +
    inf * weights.infrastructure
  return {
    solar: Number(s.toFixed(2)),
    area: Number(a.toFixed(2)),
    grid: Number(g.toFixed(2)),
    slope: Number(sl.toFixed(2)),
    infrastructure: Number(inf.toFixed(2)),
    total: Number(total.toFixed(2)),
  }
}

/**
 * Resolve CSS semantic color token for a 0–100 suitability score.
 */
export function scoreColor(score) {
  if (score === null || score === undefined) return 'var(--text-secondary)'
  if (score >= 80) return 'var(--success-color)'
  if (score >= 60) return 'var(--good-color)'
  if (score >= 40) return 'var(--warning-color)'
  if (score >= 20) return 'var(--poor-color)'
  return 'var(--danger-color)'
}

/**
 * Convert a category label (e.g. "Very Poor") into a badge CSS class ("very-poor").
 */
export function badgeClass(category) {
  if (!category) return 'none'
  return String(category).toLowerCase().replace(/\s+/g, '-')
}

/**
 * Estimate nameplate solar capacity using 50% ground coverage ratio,
 * 100 W/m² panel density, 1.7 m² per 350W module, and 1.5 kW/home average.
 */
export function estimateSolarCapacity(areaSqm) {
  const area = Number(areaSqm || 0)
  const mw = (area * 0.5 * 0.1) / 1000
  const panels = Math.floor((area * 0.5) / 1.7)
  const homes = Math.floor((mw * 1000) / 1.5)
  return { mw, panels, homes }
}
