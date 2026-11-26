# SolarAnalyzer — Feature Documentation

This document maps each implemented user feature across Frontend, Backend API, and Database layers.

---

## 1. Dashboard (`DashboardView.vue`)
- **Frontend:** Displays 4 KPI cards (`StatCard.vue`), an interactive map (`SolarMap.vue`), a Selected Site Summary card with SVG progress ring, 3 charts (`DistributionChart`, `FactorChart`, `IrradianceAreaScatter`), and Top 10 Recommended Sites (desktop table / mobile ranked cards).
- **Backend / API:** `GET /api/sites` and `GET /api/statistics`.
- **Database:** Reads `sites` joined with latest `analysis_results`.

## 2. Interactive Map (`MapView.vue` + `SolarMap.vue`)
- **Frontend:** Full-viewport Leaflet map with Satellite (Esri), Terrain (OpenTopoMap), and Street/Dark (CARTO) layers, color-coded circle markers, toggleable spatial grid clustering, site jump search, fit-all bounds, and collapsible mobile filter drawer. Uses `ResizeObserver` + `invalidateSize()` to prevent blank/clipped rendering.
- **Backend / API:** `GET /api/sites`.

## 3. Site Management & All Sites (`SitesView.vue`)
- **Frontend:** Desktop paginated table (`10 / 25 / 50` per page) and mobile card grid (`≤ 767px`) with collapsible filter panel.
- **Backend / API:** `GET /api/sites` with `min_score`, `max_score`, `land_type`, `sort_by`, `sort_order`, `limit`, `offset`.

## 4. Site Details (`SiteDetailView.vue`)
- **Frontend:** Displays coordinates, elevation, 7 raw site parameters, 5-factor score breakdown with weight contributions, weights snapshot pills, a 360px Leaflet location map, and estimated solar capacity (`MW`, 350W panels, homes powered via `estimateSolarCapacity()`).
- **Backend / API:** `GET /api/sites/{site_id}`.

## 5. Suitability Analysis & Configurable Weights (`AnalyzeView.vue`)
- **Frontend:** 5 range sliders (`44px` mobile touch target) with live percentage validation (`sum == 100%`), strategy presets (`Default`, `Solar Priority`, `Grid Priority`, `Area Priority`), stacked weight contribution bar, live formula display, and before/after site score delta table.
- **Backend / API:** `POST /api/analyze` validates `AnalysisWeights` in Pydantic, executes `SuitabilityCalculator.calculate()`, bulk-inserts `analysis_results`, and invalidates `api_cache`.

## 6. Custom Polygon Analysis (`SolarMap.vue` + `MapView.vue`)
- **Frontend:** Users click 3+ vertices on the map to draw a polygon. `geospatial.js` validates vertices (`isValidPolygon`), filters sites inside/on boundary (`pointInPolygon`), calculates spherical geodesic area (`calculateGeodesicAreaSqm`), and displays site count, average score, site land area, estimated MW capacity, and drawn polygon hectares.

## 7. Dataset Upload (`DatasetModal.vue`)
- **Frontend:** Drag-and-drop / file-picker modal supporting `.csv`, `.json`, and `.geojson` files up to `5 MB`.
- **Backend / API:** `POST /api/sites/upload` validates UTF-8, required columns, finite numbers, coordinate bounds (`[-90, 90]`, `[-180, 180]`), skips duplicate `(site_name, lat, lon)` rows, persists new `Site` + `AnalysisResult` rows, and invalidates `api_cache`.

## 8. Filtering & Sorting
- **Frontend & Backend:** Supports combined filtering (`search`, `min_score`, `max_score`, `land_type`, `minIrradiance`, `minArea`, `maxGridDistance`, `maxSlope`) and ascending/descending sorting by score, solar irradiance, land area, grid distance, slope, road distance, and site name.

## 9. CSV & JSON Export (`SitesView.vue`, `DashboardView.vue`)
- **Backend / API:** `GET /api/export?format=csv|json&min_score=...` streams CSV (with `_safe_csv_cell` formula-injection protection) or returns structured JSON with timestamped `Content-Disposition` filename.

## 10. Multi-Site Comparison (`SitesView.vue` + `SiteComparisonChart.vue`)
- **Frontend:** Users select 2–4 sites via table checkboxes and click **Compare** to open a grouped Chart.js bar chart comparing all 5 normalized factor scores and total score side-by-side.

## 11. Data Visualization Charts (`frontend/src/components/charts/`)
- `DistributionChart.vue` (Donut with center metric & percentage legend)
- `FactorChart.vue` (Horizontal bar chart with value labels)
- `IrradianceAreaScatter.vue` (Scatter plot colored by suitability category)
- `TopSitesBarChart.vue` (Ranked top-10 bar chart)
- `SiteComparisonChart.vue` (Multi-site grouped bar chart)

## 12. Theme Switching (`useTheme.js` + `main.css` + `index.html`)
- **Frontend:** Light Mode (`#F4F7FC`) is the default for first-time visits via an inline `<script>` in `index.html` (preventing FOUC). Clicking the **Light / Dark** toggle updates `<html data-theme>`, persists in `localStorage`, and reactively updates CSS variables, Leaflet base layers, and Chart.js palettes.
