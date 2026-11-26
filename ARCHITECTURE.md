# SolarAnalyzer — System Architecture

---

## 1. Overall System Architecture

SolarAnalyzer is a decoupled client-server web application:

```mermaid
flowchart LR
    User["User Browser\n(Desktop / Mobile)"] --> Vue["Vue 3 Frontend\n(Pinia + Router + Leaflet + Chart.js)"]
    Vue -->|"/api/* HTTP/JSON"| Proxy["Vite Dev Proxy / Nginx"]
    Proxy --> FastAPI["FastAPI Backend\n(Routers + Pydantic v2)"]
    FastAPI --> Scoring["SuitabilityCalculator\n(backend/app/services/scoring.py)"]
    FastAPI --> Cache["TTLCache\n(backend/app/services/cache.py)"]
    FastAPI --> ORM["SQLAlchemy 2.0 ORM\n(queries.py + models/site.py)"]
    ORM --> MySQL[("MySQL 8.0+\nsites, analysis_parameters, analysis_results")]
```

---

## 2. Frontend Architecture (`frontend/src/`)

- **Application Shell (`App.vue`):** Persistent left navigation sidebar on desktop, compact top header with global site search & Light/Dark toggle, and safe-area-aware bottom navigation on mobile (`≤ 767px`).
- **Centralized Theme (`composables/useTheme.js` + `assets/main.css`):** Light Mode (`#F4F7FC`) is the default on first load (via inline `<script>` in `index.html` to prevent FOUC). Dark Mode (`#0B1220`) is persisted in `localStorage` under `solar_theme` and drives both CSS variables and Chart.js palettes.
- **State & API Layer (`stores/sites.js` + `services/api.js`):** Pinia centralizes site data, filters, custom weights, score deltas, and toast notifications. All HTTP communication goes through `services/api.js` (Axios).
- **Views (`views/`):** Lazy-loaded routes via Vue Router (`DashboardView`, `MapView`, `SitesView`, `AnalyzeView`, `SiteDetailView`).
- **Reusable Components & Utilities:**
  - `components/SolarMap.vue`: Leaflet map with `ResizeObserver`-backed `invalidateSize()`, Satellite/Terrain/Street layers, spatial grid clustering, and native polygon drawing.
  - `utils/scoring.js`: Shared 0–100 factor normalization, semantic color/badge mapping, and capacity estimation.
  - `utils/geospatial.js`: Haversine distance, boundary-inclusive `pointInPolygon`, polygon validation, and spherical geodesic area (`calculateGeodesicAreaSqm`).

---

## 3. Backend Architecture (`backend/app/`)

- **Routers (`routers/`):** Thin HTTP layer handling request parsing and status codes (`sites.py`, `analyze.py`, `statistics.py`, `export.py`).
- **Services (`services/`):**
  - `scoring.py`: `SuitabilityCalculator` and `ScoreWeights` implementing the 5-factor normalized scoring rules and weight sum validation.
  - `queries.py`: Shared `get_latest_result_subquery()` window-function query and `get_score_category()`.
  - `cache.py`: Thread-safe 60-second `TTLCache` for `/api/statistics`.
- **Models & Schemas (`models/site.py`, `schemas/site.py`):** SQLAlchemy 2.0 `DeclarativeBase` models paired with Pydantic v2 `ConfigDict` schemas.
- **Configuration & Error Handling (`config.py`, `database.py`, `main.py`):** Environment-driven `Settings`, pooled SQLAlchemy engine with `pool_pre_ping=True`, and global `SQLAlchemyError` / `Exception` handlers.

---

## 4. Database Architecture (`database_schema.sql`)

Three core InnoDB tables:
1. **`sites`**: Spatial coordinates (`latitude`, `longitude`), physical measurements (`area_sqm`, `solar_irradiance_kwh`, `grid_distance_km`, `slope_degrees`, `road_distance_km`, `elevation_m`), and classification (`land_type`, `region`), indexed on `latitude`, `longitude`, `region`, `land_type`.
2. **`analysis_parameters`**: Configurable default weights (`0.35`, `0.25`, `0.20`, `0.15`, `0.05`) with `CHECK (weight_value >= 0 AND weight_value <= 1)`.
3. **`analysis_results`**: Historical record of every scoring run (`site_id` FK with `ON DELETE CASCADE`, 5 component scores, `total_suitability_score`, `parameters_snapshot` JSON).

Because multiple recalculations are stored over time, `get_latest_result_subquery()` uses `ROW_NUMBER() OVER (PARTITION BY site_id ORDER BY analysis_timestamp DESC, result_id DESC)` to retrieve the latest score per site without N+1 queries.

---

## 5. Site Suitability Analysis Workflow

```mermaid
sequenceDiagram
    participant U as User (AnalyzeView)
    participant P as Pinia Store
    participant API as POST /api/analyze
    participant Calc as SuitabilityCalculator
    participant DB as MySQL (analysis_results)

    U->>P: Adjust 5 weight sliders (sum = 100%)
    P->>P: Validate weightsValid & snapshot previousScores
    P->>API: POST /api/analyze { weights }
    API->>API: Pydantic model_validator checks sum == 1.0 (±0.001)
    API->>DB: SELECT all sites
    loop Each site
        API->>Calc: calculate(irradiance, area, grid, slope, road)
        Calc-->>API: Component scores + weighted total
    end
    API->>DB: Bulk INSERT analysis_results + parameters_snapshot
    API->>API: api_cache.invalidate_all()
    API-->>P: 200 OK { sites_updated, top_site }
    P->>P: Refresh sites & statistics, compute scoreDeltas
```

---

## 6. Dataset Upload, Polygon Analysis & Export Workflows

- **Dataset Upload (`POST /api/sites/upload`):** Enforces extension (`.csv`, `.json`, `.geojson`) and `5 MB` size cap → parses rows/GeoJSON features → validates finite numbers, coordinate bounds (`[-90, 90]`, `[-180, 180]`), and non-negative distances → deduplicates against `(site_name, rounded_lat, rounded_lon)` → inserts `Site` + initial `AnalysisResult` → invalidates cache.
- **Polygon Analysis (`SolarMap.vue` + `MapView.vue`):** User clicks 3+ vertices on the Leaflet canvas → `isValidPolygon()` checks bounds & non-zero area → `pointInPolygon()` filters sites (including boundary points) → `calculateGeodesicAreaSqm()` computes spherical Earth area → displays site count, average score, site land area, estimated MW capacity, and drawn polygon hectares.
- **Export (`GET /api/export`):** Fetches latest joined site rows (optionally filtered by `min_score`), sanitizes CSV cells against spreadsheet formula injection (`_safe_csv_cell`), and streams `.csv` or `.json`.
