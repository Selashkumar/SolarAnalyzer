# SolarAnalyzer — Geospatial Solar Site Intelligence Platform

A full-stack spatial decision-support web application built for the Datasee.AI Full-Stack Developer technical assessment to evaluate, rank, and visualize potential solar panel installation sites.

---

## 1. Problem Statement

Utility-scale solar site selection requires balancing competing spatial factors—solar irradiance, contiguous land area, power grid proximity, terrain slope, and road access. Raw spreadsheets of site coordinates and measurements make it difficult for planners to compare candidates or test how shifting project priorities affects site rankings.

SolarAnalyzer turns spatial site datasets into an interactive geospatial platform with multi-factor suitability scoring, live weight sensitivity analysis, polygon area selection, and exportable reports.

---

## 2. Key Features

- **Suitability Scoring Engine:** Normalizes 5 spatial factors to `0–100` and computes a weighted suitability score (`backend/app/services/scoring.py` and `frontend/src/utils/scoring.js`).
- **Interactive Geospatial Map:** Leaflet map with Satellite, Terrain, and Street/Dark layers, color-coded markers, spatial clustering, site search, fit-all bounds, and custom polygon drawing with geodesic area calculation.
- **Dataset Upload & Persistence:** Upload `.csv`, `.json`, or `.geojson` datasets (`POST /api/sites/upload`) with coordinate/range validation, duplicate detection, and automatic scoring in MySQL.
- **Custom Weight Analysis:** Interactive sliders with `100%` sum validation, strategy presets (`Default`, `Solar Priority`, `Grid Priority`, `Area Priority`), and before/after score deltas.
- **Analytics & Comparison:** Score distribution donut, factor performance bar chart, irradiance vs. land area scatter plot, Top 10 ranking, and 2–4 site multi-factor comparison modal.
- **Dual Theme & Responsive UI:** Light Mode default with persistent Dark Mode toggle (`localStorage`), desktop sidebar, and safe-area-aware mobile bottom navigation.
- **CSV / JSON Export:** Filtered data export with CSV formula-injection protection.

---

## 3. Application Output & Screenshots

### Dashboard & KPI Overview
![SolarAnalyzer Dashboard](./docs/screenshots/01-dashboard.jpg)

### Interactive Map & Spatial Filters
![SolarAnalyzer Interactive Map](./docs/screenshots/02-interactive-map.jpg)

### All Candidate Sites
![SolarAnalyzer All Sites](./docs/screenshots/03-all-sites.jpg)

### Multi-Site Comparison
![SolarAnalyzer Multi-Site Comparison](./docs/screenshots/04-multi-site-comparison.jpg)

### Custom Suitability Analysis
![SolarAnalyzer Custom Analysis](./docs/screenshots/05-custom-analysis.jpg)

### Site Details & Score Breakdown
![SolarAnalyzer Site Details](./docs/screenshots/06-site-details.jpg)

---

## 4. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Vue 3 (Composition API), Vite 6, Pinia, Vue Router 4, Axios, Leaflet, Chart.js (`vue-chartjs`), Lucide Icons (`lucide-vue-next`) |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, PyMySQL, Uvicorn |
| **Database** | MySQL 8.0+ (`sites`, `analysis_parameters`, `analysis_results`, `sites_with_scores` view) |
| **Testing & CI** | Pytest (backend unit + integration), Node Test Runner (`node --test`), GitHub Actions |
| **Containers** | Docker, Docker Compose, Nginx |

---

## 4. Architecture Overview

The Vue 3 SPA communicates with the FastAPI REST API over `/api/*` (proxied via Vite in development or Nginx in Docker). FastAPI delegates scoring to `SuitabilityCalculator`, queries MySQL via SQLAlchemy ORM, and caches summary statistics in a thread-safe TTL cache invalidated on data mutations.

See [ARCHITECTURE.md](./ARCHITECTURE.md) for detailed diagrams and workflows.

---

## 5. Project Folder Structure

```text
solar-site-analyzer/
├── .github/workflows/ci.yml      # GitHub Actions CI (pytest + npm test + vite build)
├── .gitignore                    # Excludes .env, venv/, node_modules/, dist/, caches
├── docker-compose.yml            # Multi-container orchestration (db, backend, frontend)
├── database_schema.sql           # MySQL schema, views, stored procedure & function
├── solar_sites_data.csv          # Initial 50-site Tamil Nadu spatial dataset
├── Scoring_Calculation_Reference.md
├── README.md
├── API_DOCUMENTATION.md
├── ARCHITECTURE.md
├── LIMITATIONS.md
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, global exception handlers
│   │   ├── config.py             # Pydantic Settings (.env)
│   │   ├── database.py           # SQLAlchemy 2.0 engine, DeclarativeBase, get_db
│   │   ├── models/site.py        # ORM models (Site, AnalysisParameter, AnalysisResult)
│   │   ├── schemas/site.py       # Pydantic v2 request/response schemas
│   │   ├── routers/              # sites.py, analyze.py, statistics.py, export.py
│   │   └── services/             # scoring.py, queries.py, cache.py
│   ├── scripts/load_data.py      # CSV -> MySQL seeder & initial scorer
│   ├── tests/                    # test_scoring.py, test_api.py
│   ├── .env.example
│   ├── requirements.txt
│   ├── pytest.ini
│   └── Dockerfile
└── frontend/
    ├── public/solar-banner.jpg
    ├── src/
    │   ├── assets/main.css       # Light/Dark semantic CSS variables & base styles
    │   ├── composables/useTheme.js
    │   ├── components/           # SolarMap.vue, StatCard.vue, DatasetModal.vue, charts/
    │   ├── router/index.js
    │   ├── services/api.js       # Axios client
    │   ├── stores/sites.js       # Pinia state store
    │   ├── utils/                # scoring.js, geospatial.js
    │   ├── views/                # DashboardView, MapView, SitesView, AnalyzeView, SiteDetailView
    │   ├── App.vue
    │   └── main.js
    ├── tests/frontend.test.mjs   # Node unit tests (scoring, geospatial, theme)
    ├── package.json
    ├── vite.config.js
    └── Dockerfile
```

---

## 6. Prerequisites

- **Python:** `3.12+`
- **Node.js:** `20+` (tested on `v24.22.0`)
- **MySQL:** `8.0+` Community Server
- **Docker & Docker Compose (optional):** for containerized setup

---

## 7. Environment Variable Configuration

Copy `backend/.env.example` to `backend/.env` and set your MySQL credentials:

```ini
DB_HOST=localhost
DB_PORT=3306
DB_NAME=solar_site_analyzer
DB_USER=root
DB_PASSWORD=your_password_here

DEBUG=false
APP_NAME=Solar Site Analyzer API
APP_VERSION=1.0.0
ALLOWED_ORIGINS=["http://localhost:5173","http://localhost:5174","http://127.0.0.1:5173","http://localhost:3000","http://localhost:4200"]
```

> **Note:** Never commit `backend/.env` to version control. It is excluded by `.gitignore`.

---

## 8. Local Setup & Startup (Windows PowerShell)

### Step 1: Database Setup (MySQL)

```powershell
# Create database and apply schema
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS solar_site_analyzer;"
Get-Content .\database_schema.sql | mysql -u root -p solar_site_analyzer
```

### Step 2: Backend Installation & Startup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env with your MySQL password

# Seed sample data (50 sites) and calculate initial scores
python scripts\load_data.py

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```

### Step 3: Frontend Installation & Startup

Open a new PowerShell terminal:

```powershell
cd frontend
npm install
npm run dev
```

---

## 9. Docker Setup

From the `solar-site-analyzer/` root directory:

```powershell
docker-compose up --build
```

Services started:
- **MySQL (`db`):** initializes `database_schema.sql`
- **FastAPI (`backend`):** runs `python scripts/load_data.py` then `uvicorn app.main:app --host 0.0.0.0 --port 8000`
- **Nginx + Vue (`frontend`):** serves built SPA on port `80` and proxies `/api` to `backend:8000`

---

## 10. Running Tests & Production Build

### Backend Tests (`pytest`)
```powershell
cd backend
.\venv\Scripts\pytest.exe tests/ -v
```

### Frontend Unit Tests (`node --test`)
```powershell
cd frontend
npm test
```

### Frontend Production Build
```powershell
cd frontend
npm run build
```

---

## 11. Application URLs & Default Ports

| Service | Local Dev URL | Docker URL |
|---|---|---|
| **Frontend App** | `http://localhost:5173` | `http://localhost:80` |
| **Backend API** | `http://localhost:8000` | `http://localhost:8000` |
| **Swagger UI** | `http://localhost:8000/docs` | `http://localhost:8000/docs` |
| **ReDoc** | `http://localhost:8000/redoc` | `http://localhost:8000/redoc` |
| **MySQL** | `localhost:3306` | `localhost:3306` |

---

## 12. Dataset Format & Upload Instructions

Datasets can be uploaded from the Dashboard **Upload Dataset** modal or `POST /api/sites/upload`.

- **Supported Formats:** `.csv`, `.json` (array or `{"data": [...]}`), `.geojson` (`FeatureCollection` with `Point` geometry)
- **Max File Size:** `5 MB` (UTF-8)
- **Required Fields:** `site_name`, `latitude`, `longitude`, `area_sqm`, `solar_irradiance_kwh`, `grid_distance_km`, `slope_degrees`, `road_distance_km`
- **Optional Fields:** `elevation_m` (default `0`), `land_type` (default `"Open Land"`), `region` (default `"Unknown"`)
- **Validation:** Rejects `NaN`/`Infinity`, out-of-bounds coordinates (`lat ∈ [-90, 90]`, `lon ∈ [-180, 180]`), negative physical measurements, and slope outside `[0, 90]`. Duplicate `(site_name, rounded_lat, rounded_lon)` records are skipped safely.

---

## 13. Documentation Index

- [Architecture Documentation](./ARCHITECTURE.md) — 10-diagram technical architecture & workflows
- [API Documentation](./API_DOCUMENTATION.md) — Complete REST API reference & examples
- [Database Documentation](./DATABASE_DOCUMENTATION.md) — MySQL schema, ER diagram, views & procedures
- [Feature Documentation](./FEATURE_DOCUMENTATION.md) — End-to-end breakdown of all 13 implemented features
- [Development Roadmap](./DEVELOPMENT_ROADMAP.md) — Short, medium, and long-term enhancements
- [Known Limitations](./LIMITATIONS.md) — Current technical, security, and deployment limitations
