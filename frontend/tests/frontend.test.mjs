import test from 'node:test'
import assert from 'node:assert/strict'

import {
  solarScore,
  areaScore,
  gridScore,
  slopeScore,
  infraScore,
  calculateSuitability,
} from '../src/utils/scoring.js'

import {
  haversineDistanceKm,
  isValidPolygon,
  pointInPolygon,
  calculateGeodesicAreaSqm,
} from '../src/utils/geospatial.js'

// Mock localStorage & document before importing useTheme
const memStorage = new Map()
globalThis.localStorage = {
  getItem: (k) => (memStorage.has(k) ? memStorage.get(k) : null),
  setItem: (k, v) => memStorage.set(k, String(v)),
  removeItem: (k) => memStorage.delete(k),
  clear: () => memStorage.clear(),
}
const attrs = {}
globalThis.document = {
  createElement: () => ({ content: {} }),
  documentElement: {
    setAttribute: (k, v) => { attrs[k] = v },
    getAttribute: (k) => attrs[k],
  },
}

const { useTheme } = await import('../src/composables/useTheme.js')

test('Scoring: individual factor normalizations & boundaries', () => {
  assert.equal(solarScore(5.5), 100)
  assert.equal(solarScore(2.9), 0)
  assert.equal(solarScore(4.25), 50)

  assert.equal(areaScore(50000), 100)
  assert.equal(areaScore(4999), 0)
  assert.equal(areaScore(27500), 50)

  assert.equal(gridScore(1.0), 100)
  assert.equal(gridScore(20.0), 0)
  assert.equal(gridScore(10.5), 50)

  assert.equal(slopeScore(5.0), 100)
  assert.equal(slopeScore(10.0), 75)
  assert.equal(slopeScore(15.0), 50)
  assert.equal(slopeScore(17.5), 25)
  assert.equal(slopeScore(21.0), 0)

  assert.equal(infraScore(0.5), 100)
  assert.equal(infraScore(5.0), 0)
  assert.equal(infraScore(2.75), 50)
})

test('Scoring: weighted total matches backend formula', () => {
  const res = calculateSuitability({
    solar_irradiance_kwh: 6.2,
    area_sqm: 95000,
    grid_distance_km: 0.5,
    slope_degrees: 0.8,
    road_distance_km: 0.2,
  })
  assert.equal(res.total, 100)
})

test('Geospatial: pointInPolygon inside, outside, and on boundary', () => {
  const square = [
    [11.0, 77.0],
    [11.0, 77.2],
    [11.2, 77.2],
    [11.2, 77.0],
  ]
  assert.equal(isValidPolygon(square), true)
  assert.equal(pointInPolygon(11.1, 77.1, square), true)   // inside
  assert.equal(pointInPolygon(11.3, 77.1, square), false)  // outside
  assert.equal(pointInPolygon(11.0, 77.1, square), true)   // on boundary
})

test('Geospatial: invalid polygons rejected', () => {
  assert.equal(isValidPolygon([]), false)
  assert.equal(isValidPolygon([[11.0, 77.0], [11.1, 77.1]]), false) // < 3 vertices
  assert.equal(isValidPolygon([[11.0, 77.0], [11.0, 77.0], [11.0, 77.0]]), false) // zero area
  assert.equal(isValidPolygon([[95.0, 77.0], [11.0, 77.1], [11.1, 77.2]]), false) // invalid lat
})

test('Geospatial: geodesic area and Haversine distance accuracy', () => {
  const square = [
    [11.0, 77.0],
    [11.0, 77.1],
    [11.1, 77.1],
    [11.1, 77.0],
  ]
  const areaSqm = calculateGeodesicAreaSqm(square)
  // ~0.1 deg lat (~11.1 km) x ~0.1 deg lon at 11N (~10.9 km) ≈ 121 km² = 121,000,000 m²
  assert.ok(areaSqm > 115_000_000 && areaSqm < 126_000_000, `Unexpected area: ${areaSqm}`)

  const distKm = haversineDistanceKm(11.0, 77.0, 11.1, 77.0)
  assert.ok(distKm > 11.0 && distKm < 11.2, `Unexpected Haversine distance: ${distKm}`)
})

test('Theme: Light Mode is default, persists Dark toggle in localStorage', () => {
  const { theme, isDark, setTheme, toggleTheme, chartPalette } = useTheme()

  // Initial default must be light
  assert.equal(theme.value, 'light')
  assert.equal(isDark.value, false)
  assert.equal(attrs['data-theme'], 'light')
  assert.equal(chartPalette.value.tooltipBg, '#FFFFFF')

  // Toggle to dark
  toggleTheme()
  assert.equal(theme.value, 'dark')
  assert.equal(isDark.value, true)
  assert.equal(localStorage.getItem('solar_theme'), 'dark')
  assert.equal(attrs['data-theme'], 'dark')
  assert.equal(chartPalette.value.tooltipBg, '#0E1728')

  // Restore light
  setTheme('light')
  assert.equal(localStorage.getItem('solar_theme'), 'light')
})
