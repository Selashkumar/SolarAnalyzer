# SolarAnalyzer — Technical Architecture Documentation

This document describes the production architecture, internal module boundaries, spatial algorithms, and operational workflows of **SolarAnalyzer** (Vue 3 + FastAPI + MySQL).

---

## 1. Complete System Architecture

```mermaid
flowchart TB
    User["User (Desktop / Mobile Browser)"] --> Proxy["Vite Dev Proxy / Nginx Reverse Proxy"]

    subgraph Frontend["Vue 3 Frontend (frontend/src)"]
        Router["Vue Router (router/index.js)"]
        Pages["Pages: DashboardView, MapView, SitesView, AnalyzeView, SiteDetailView"]
        SharedUI["Shared UI: SolarMap, StatCard, DatasetModal, ToastContainer, Charts"]
        Pinia["Pinia Store (stores/sites.js)"]
        ApiClient["Axios Service (services/api.js)"]
        Utils["Utils: scoring.js, geospatial.js, useTheme.js"]
        Router --> Pages
        Pages --> SharedUI
        Pages --> Pinia
        SharedUI --> Utils
        Pinia --> ApiClient
    end

    Proxy -->|"Static SPA /assets"| Frontend
    ApiClient -->|"/api/* HTTP/JSON"| FastAPI

    subgraph Backend["FastAPI Backend (backend/app)"]
        FastAPI["FastAPI App (main.py + Global Exception Handlers)"]
        Routers["API Routers: sites.py, analyze.py, statistics.py, export.py"]
        Pydantic["Pydantic v2 Validation (schemas/site.py)"]
        Scoring["Solar Scoring Engine (services/scoring.py)"]
        SpatialVal["Upload & Coordinate Validator (_validate_and_parse_row)"]
        Queries["Shared Query Layer (services/queries.py)"]
        Cache["In-Memory TTL Cache (services/cache.py)"]
        ORM["SQLAlchemy 2.0 ORM (models/site.py, database.py)"]

        FastAPI --> Routers
        Routers --> Pydantic
        Routers --> Scoring
        Routers --> SpatialVal
        Routers --> Queries
        Routers --> Cache
        Queries --> ORM
        Routers --> ORM
    end

    ORM -->|"PyMySQL Connection Pool"| MySQL[("MySQL 8.0+ Database\nsolar_site_analyzer")]
```

**Explanation:** Users interact with the Vue 3 SPA served by Vite (development) or Nginx (Docker). All `/api/*` requests are proxied to FastAPI (`main.py`), which validates inputs via Pydantic v2, executes business rules in `services/scoring.py` and `services/queries.py`, caches read-heavy statistics in `TTLCache`, and persists relational records to MySQL via SQLAlchemy 2.0.

---

## 2. Frontend Component Architecture

```mermaid
flowchart TB
    App["App.vue (Sidebar, Top Header, Mobile Bottom Nav, Theme Toggle)"] --> RouterView["RouterView"]

    subgraph Views["Route Views (frontend/src/views)"]
        Dash["DashboardView.vue"]
        MapV["MapView.vue"]
        SitesV["SitesView.vue"]
        AnalyzeV["AnalyzeView.vue"]
        DetailV["SiteDetailView.vue"]
    end

    RouterView --> Views

    subgraph Components["Reusable Components (frontend/src/components)"]
        SolarMap["SolarMap.vue (Leaflet + Clustering + Polygon Draw)"]
        StatCard["StatCard.vue"]
        DatasetModal["DatasetModal.vue"]
        Toast["ToastContainer.vue"]
        Charts["Chart.js: DistributionChart, FactorChart, TopSitesBarChart, IrradianceAreaScatter, SiteComparisonChart"]
    end

    subgraph StateServices["State, Services & Utilities"]
        Store["Pinia: useSitesStore (stores/sites.js)"]
        Theme["Composable: useTheme (composables/useTheme.js)"]
        Axios["Axios Client (services/api.js)"]
        Geo["geospatial.js (Haversine, pointInPolygon, geodesicArea)"]
        ScoreUtil["scoring.js (0-100 normalization, scoreColor, badgeClass)"]
    end

    Dash --> SolarMap & StatCard & DatasetModal & Charts
    MapV --> SolarMap
    SitesV --> Charts
    AnalyzeV --> Charts
    DetailV --> SolarMap

    Views --> Store
    App --> Store & Theme & Toast
    Charts --> Theme & ScoreUtil
    SolarMap --> Theme & Geo
    Store --> Axios
```

**Explanation:** Views remain declarative and delegate all HTTP calls to `services/api.js` through Pinia (`useSitesStore`). `useTheme.js` synchronizes `<html data-theme>` and Chart.js palettes reactively.

---

## 3. Backend Architecture

```mermaid
flowchart LR
    Entry["main.py\n(FastAPI, CORS, SQLAlchemyError & Exception Handlers)"] --> R1["routers/sites.py\nGET /api/sites\nGET /api/sites/{id}\nPOST /api/sites/upload"]
    Entry --> R2["routers/analyze.py\nPOST /api/analyze"]
    Entry --> R3["routers/statistics.py\nGET /api/statistics"]
    Entry --> R4["routers/export.py\nGET /api/export"]

    R1 & R2 & R3 & R4 --> Schemas["schemas/site.py\n(Pydantic v2 ConfigDict & Validators)"]
    R1 & R2 --> Scoring["services/scoring.py\n(SuitabilityCalculator, ScoreWeights)"]
    R1 & R3 & R4 --> Queries["services/queries.py\n(get_latest_result_subquery, get_score_category)"]
    R1 & R2 & R3 --> Cache["services/cache.py\n(TTLCache 60s)"]

    Queries & R1 & R2 --> Models["models/site.py\n(Site, AnalysisParameter, AnalysisResult)"]
    Models --> DB["database.py\n(Engine, SessionLocal, get_db)"]
```

**Explanation:** Routers are thin HTTP adapters. Scoring rules live in `services/scoring.py`, window-function queries live in `services/queries.py`, and database sessions are injected per request via `Depends(get_db)`.

---

## 4. Database ER Diagram

```mermaid
erDiagram
    SITES ||--o{ ANALYSIS_RESULTS : "has history of"
    SITES {
        int site_id PK "AUTO_INCREMENT"
        varchar site_name "NOT NULL"
        decimal latitude "DECIMAL(10,7) INDEX"
        decimal longitude "DECIMAL(10,7) INDEX"
        int area_sqm "NOT NULL"
        decimal solar_irradiance_kwh "DECIMAL(4,2)"
        decimal grid_distance_km "DECIMAL(5,2)"
        decimal slope_degrees "DECIMAL(4,2)"
        decimal road_distance_km "DECIMAL(5,2)"
        int elevation_m "NOT NULL"
        varchar land_type "INDEX"
        varchar region "INDEX"
        timestamp created_at
        timestamp updated_at
    }
    ANALYSIS_RESULTS {
        int result_id PK "AUTO_INCREMENT"
        int site_id FK "ON DELETE CASCADE, INDEX"
        decimal solar_irradiance_score "DECIMAL(5,2)"
        decimal area_score "DECIMAL(5,2)"
        decimal grid_distance_score "DECIMAL(5,2)"
        decimal slope_score "DECIMAL(5,2)"
        decimal infrastructure_score "DECIMAL(5,2)"
        decimal total_suitability_score "DECIMAL(5,2) INDEX"
        timestamp analysis_timestamp "INDEX"
        json parameters_snapshot "Weights used"
    }
    ANALYSIS_PARAMETERS {
        int param_id PK "AUTO_INCREMENT"
        varchar parameter_name "UNIQUE"
        decimal weight_value "CHECK 0 <= w <= 1"
        text description
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
```

**Explanation:** `analysis_results` retains a historical audit trail of every scoring run with its `parameters_snapshot` JSON. `get_latest_result_subquery()` selects the newest row per `site_id`.

---

## 5. Solar Suitability Scoring Workflow

**Implemented Formula (`backend/app/services/scoring.py`):**

$$\text{Total Score} = 0.35 \cdot S_{\text{solar}} + 0.25 \cdot S_{\text{area}} + 0.20 \cdot S_{\text{grid}} + 0.15 \cdot S_{\text{slope}} + 0.05 \cdot S_{\text{infra}}$$

```mermaid
flowchart LR
    Input["Site Measurements\n(irradiance, area, grid, slope, road)"] --> Validate["Validate Finite & >= 0\n(math.isnan / isinf / < 0 -> ValueError)"]
    Validate --> Norm["Normalize Each Factor to 0–100\nSolar: [3.0, 5.5] -> [0, 100]\nArea: [5k, 50k] -> [0, 100]\nGrid: [1, 20] km -> [100, 0]\nSlope: 0-5:100, 5-15:100-50, 15-20:50-0\nRoad: [0.5, 5] km -> [100, 0]"]
    Norm --> Weight["Apply Weights\n(sum == 1.0 ± 0.001)"]
    Weight --> Classify["Classify Band\n80+: Excellent | 60-79: Good\n40-59: Fair | 20-39: Poor | <20: Very Poor"]
    Classify --> Persist["Bulk INSERT into analysis_results\n+ Invalidate api_cache"]
    Persist --> Resp["Return AnalyzeResponse\n(sites_updated, top_site)"]
```

---

## 6. Dataset Upload Workflow

```mermaid
flowchart LR
    UI["DatasetModal.vue\n(Select .csv / .json / .geojson)"] --> Req["POST /api/sites/upload\n(multipart/form-data)"]
    Req --> FileCheck["Check Extension & Size <= 5 MB\nDecode UTF-8"]
    FileCheck --> Parse["Parse CSV DictReader\nor JSON / GeoJSON FeatureCollection"]
    Parse --> RowVal["_validate_and_parse_row()\nFinite numbers, lat [-90,90],\nlon [-180,180], slope [0,90], >=0"]
    RowVal --> Dedup["Check Duplicate Key\n(lower(name), round(lat,4), round(lon,4))"]
    Dedup --> Insert["Insert Site + Initial AnalysisResult\ninto MySQL & Invalidate Cache"]
    Insert --> Refresh["Pinia refreshes /api/sites\n& /api/statistics"]
```

---

## 7. Polygon Analysis Workflow

```mermaid
flowchart LR
    Draw["User clicks 3+ vertices\non SolarMap.vue"] --> Valid["isValidPolygon()\n(>=3 vertices, valid coords, area > 0)"]
    Valid --> Render["Render Leaflet L.polygon\n& compute calculateGeodesicAreaSqm()"]
    Render --> Filter["pointInPolygon(lat, lng, vertices)\n(Ray casting + boundary segment check)"]
    Filter --> Stats["MapView.vue computes:\nSite count, Avg Score,\nSite Land Area (ha), Est. MW, Drawn Area (ha)"]
```

---

## 8. API Request and Response Flow

```mermaid
sequenceDiagram
    participant C as Vue 3 (Pinia + Axios)
    participant F as FastAPI Router
    participant P as Pydantic v2 Schema
    participant S as Service / Query Layer
    participant M as MySQL 8.0

    C->>F: HTTP Request (/api/sites, /api/analyze, etc.)
    F->>P: Validate Query / Body Parameters
    alt Validation Fails
        P-->>C: 422 Unprocessable Entity
    else Valid Request
        F->>S: Execute Business Logic / Cache Lookup
        S->>M: Parameterized SQLAlchemy Query
        M-->>S: Result Rows
        S-->>F: Pydantic Response Model
        F-->>C: 200 OK (JSON or CSV Stream)
    end
```

---

## 9. Docker Deployment Architecture

```mermaid
flowchart LR
    Client["Browser (:80)"] --> Nginx["solar_frontend\n(Nginx Alpine + Built Vue SPA)"]
    Nginx -->|"Static Files /"| Dist["/usr/share/nginx/html"]
    Nginx -->|"/api/* proxy_pass"| Backend["solar_backend\n(Python 3.12 + Uvicorn :8000)"]
    Backend -->|"load_data.py + SQLAlchemy"| DB[("solar_db\nMySQL 8.0 :3306\nhealthcheck: mysqladmin ping")]
    DB --- Vol["mysql_data Volume\n+ 01_schema.sql"]
```

---

## 10. Future Enhanced Architecture (Proposed — Not Yet Implemented)

```mermaid
flowchart TB
    Users["Users / Planners"] --> CDN["CloudFront / CDN"]
    CDN --> Web["Vue 3 SPA"]
    Web --> APIGW["API Gateway + JWT Auth / RBAC (Proposed)"]
    APIGW --> FastAPI["FastAPI Cluster (ECS / K8s)"]
    FastAPI --> Redis[("Redis Cache & Broker (Proposed)")]
    FastAPI --> Celery["Celery Spatial Workers (Proposed)"]
    Celery --> NASA["NASA POWER / PVGIS APIs (Proposed)"]
    FastAPI & Celery --> PostGIS[("PostgreSQL + PostGIS (Proposed)\nGIST Spatial Indexes & MVT Tiles")]

    classDef proposed stroke-dasharray: 5 5,stroke:#2563EB;
    class APIGW,Redis,Celery,NASA,PostGIS proposed;
```

*Dashed components represent future architectural enhancements documented in `DEVELOPMENT_ROADMAP.md` and are not part of the current implementation.*

---

## 11. Architecture Decisions & Trade-offs

| Decision | Choice | Rationale | Trade-off |
|---|---|---|---|
| **Backend Framework** | FastAPI | Native Pydantic v2 validation, automatic OpenAPI `/docs`, high performance | Less built-in admin UI than Django |
| **ORM & Queries** | SQLAlchemy 2.0 + `ROW_NUMBER()` | Parameterized SQL injection safety and single-query latest-score joins | Window functions require MySQL 8.0+ |
| **Frontend Framework** | Vue 3 + Pinia | Lightweight reactive state and clean Composition API separation | JavaScript used instead of TypeScript |
| **Map & Spatial Math** | Leaflet + WGS84 Spherical Math | Zero-token open-source mapping and accurate geodesic polygon areas | Client-side polygon filtering suited for ≤5,000 sites |
| **Caching** | In-process `TTLCache` | Zero external infrastructure required for single-instance deployment | Must be replaced by Redis if horizontally scaled |
