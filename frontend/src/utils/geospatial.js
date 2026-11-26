/**
 * Geospatial Utilities (EPSG:4326 / WGS84)
 * ----------------------------------------
 * Provides geographic distance, boundary-aware point-in-polygon containment,
 * polygon validation, and spherical geodesic area calculation.
 */

const EARTH_RADIUS_M = 6371008.8 // IUGG mean Earth radius in meters
const DEG_TO_RAD = Math.PI / 180

/**
 * Great-circle Haversine distance between two [lat, lng] coordinates in km.
 */
export function haversineDistanceKm(lat1, lng1, lat2, lng2) {
  const dLat = (lat2 - lat1) * DEG_TO_RAD
  const dLng = (lng2 - lng1) * DEG_TO_RAD
  const rLat1 = lat1 * DEG_TO_RAD
  const rLat2 = lat2 * DEG_TO_RAD

  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(rLat1) * Math.cos(rLat2) * Math.sin(dLng / 2) ** 2
  return 2 * (EARTH_RADIUS_M / 1000) * Math.asin(Math.min(1, Math.sqrt(a)))
}

/**
 * Validate that a polygon has >= 3 distinct finite [lat, lng] vertices.
 */
export function isValidPolygon(polygon) {
  if (!Array.isArray(polygon) || polygon.length < 3) return false
  for (const pt of polygon) {
    if (!Array.isArray(pt) || pt.length < 2) return false
    const [lat, lng] = pt
    if (!Number.isFinite(lat) || !Number.isFinite(lng)) return false
    if (lat < -90 || lat > 90 || lng < -180 || lng > 180) return false
  }
  return calculateGeodesicAreaSqm(polygon) > 0
}

/**
 * Check if a point (lat, lng) lies on segment (a, b) within epsilon tolerance.
 */
function isPointOnSegment(lat, lng, a, b, eps = 1e-9) {
  const [ax, ay] = a
  const [bx, by] = b
  const cross = Math.abs((lng - ay) * (bx - ax) - (lat - ax) * (by - ay))
  if (cross > eps) return false
  const dot = (lat - ax) * (bx - ax) + (lng - ay) * (by - ay)
  if (dot < -eps) return false
  const lenSq = (bx - ax) ** 2 + (by - ay) ** 2
  return dot <= lenSq + eps
}

/**
 * Boundary-inclusive point-in-polygon check (ray casting + edge tolerance).
 * @param {number} lat
 * @param {number} lng
 * @param {Array<[number, number]>} polygon
 */
export function pointInPolygon(lat, lng, polygon) {
  if (!Array.isArray(polygon) || polygon.length < 3) return false
  if (!Number.isFinite(lat) || !Number.isFinite(lng)) return false

  let inside = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const a = polygon[j]
    const b = polygon[i]
    if (isPointOnSegment(lat, lng, a, b)) return true

    const xi = b[0], yi = b[1]
    const xj = a[0], yj = a[1]
    const intersect =
      (yi > lng) !== (yj > lng) &&
      lat < ((xj - xi) * (lng - yi)) / ((yj - yi) || 1e-12) + xi
    if (intersect) inside = !inside
  }
  return inside
}

/**
 * Geodesic polygon area on a sphere (Chamberlain-Duquette algorithm, in m²).
 * Accounts for latitude cosine scaling instead of treating degrees as flat Cartesian units.
 */
export function calculateGeodesicAreaSqm(polygon) {
  if (!Array.isArray(polygon) || polygon.length < 3) return 0
  let area = 0
  const n = polygon.length
  for (let i = 0; i < n; i++) {
    const [lat1, lng1] = polygon[i]
    const [lat2, lng2] = polygon[(i + 1) % n]
    area +=
      (lng2 - lng1) *
      DEG_TO_RAD *
      (2 + Math.sin(lat1 * DEG_TO_RAD) + Math.sin(lat2 * DEG_TO_RAD))
  }
  return Math.abs((area * EARTH_RADIUS_M * EARTH_RADIUS_M) / 2)
}
