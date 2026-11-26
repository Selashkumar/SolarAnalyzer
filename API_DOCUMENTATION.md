# SolarAnalyzer — API Documentation

**Base URL (Local):** `http://localhost:8000`  
**Interactive Swagger UI:** `http://localhost:8000/docs`  
**ReDoc:** `http://localhost:8000/redoc`  
**OpenAPI JSON Schema:** `http://localhost:8000/openapi.json`

All endpoints return JSON (except `GET /api/export?format=csv` which streams `text/csv`).

---

## 1. Health Checks

### `GET /`
- **Purpose:** Basic service metadata and status check.
- **Response (`200 OK`):**
```json
{
  "app": "Solar Site Analyzer API",
  "version": "1.0.0",
  "status": "running",
  "docs": "/docs"
}
```

### `GET /health`
- **Purpose:** Lightweight liveness probe for Docker / load balancers.
- **Response (`200 OK`):**
```json
{
  "status": "healthy"
}
```

---

## 2. Site Management, Filtering & Sorting

### `GET /api/sites`
- **Purpose:** List sites joined with their latest suitability score, supporting filtering, sorting, and pagination.
- **Query Parameters:**
  - `min_score` (`float`, optional, `0 <= x <= 100`)
  - `max_score` (`float`, optional, `0 <= x <= 100`)
  - `land_type` (`string`, optional, case-insensitive substring match)
  - `region` (`string`, optional, case-insensitive substring match)
  - `sort_by` (`string`, default `total_suitability_score`; supports `total_suitability_score`, `area_sqm`, `solar_irradiance_kwh`, `grid_distance_km`, `slope_degrees`, `road_distance_km`, `site_name`)
  - `sort_order` (`string`, default `desc`, pattern `^(asc|desc)$`)
  - `limit` (`int`, default `50`, `1 <= limit <= 500`)
  - `offset` (`int`, default `0`, `offset >= 0`)
- **Database Operations:** Joins `sites` with `get_latest_result_subquery()` (`ROW_NUMBER()` over `site_id` ordered by `analysis_timestamp DESC, result_id DESC`).
- **Response (`200 OK`):**
```json
{
  "total": 50,
  "limit": 50,
  "offset": 0,
  "items": [
    {
      "site_id": 9,
      "site_name": "Sulur Airbase Adjacent",
      "latitude": 11.0244,
      "longitude": 77.1686,
      "area_sqm": 95000,
      "solar_irradiance_kwh": 6.2,
      "grid_distance_km": 0.5,
      "slope_degrees": 0.8,
      "road_distance_km": 0.2,
      "elevation_m": 405,
      "land_type": "Open Land",
      "region": "Tamil Nadu",
      "total_suitability_score": 100.0,
      "score_category": "Excellent",
      "analysis_timestamp": "2026-11-26T13:44:03"
    }
  ]
}
```
- **Errors:** `422 Unprocessable Entity` for invalid query parameter bounds or `sort_order`.

---

## 3. Site Details

### `GET /api/sites/{site_id}`
- **Purpose:** Retrieve full site parameters, latest component score breakdown, and weight snapshot.
- **Path Parameters:**
  - `site_id` (`int`, required)
- **Response (`200 OK`):**
```json
{
  "site_id": 7,
  "site_name": "Coimbatore Tech Park",
  "latitude": 11.0168,
  "longitude": 76.9558,
  "area_sqm": 28000,
  "solar_irradiance_kwh": 5.4,
  "grid_distance_km": 1.5,
  "slope_degrees": 2.8,
  "road_distance_km": 0.4,
  "elevation_m": 415,
  "land_type": "Industrial",
  "region": "Tamil Nadu",
  "score_breakdown": {
    "solar_irradiance_score": 96.0,
    "area_score": 51.11,
    "grid_distance_score": 97.37,
    "slope_score": 100.0,
    "infrastructure_score": 100.0
  },
  "total_suitability_score": 85.85,
  "score_category": "Excellent",
  "analysis_timestamp": "2026-11-26T13:44:03",
  "parameters_snapshot": {
    "solar_weight": 0.35,
    "area_weight": 0.25,
    "grid_weight": 0.2,
    "slope_weight": 0.15,
    "infra_weight": 0.05
  }
}
```
- **Errors:** `404 Not Found` if `site_id` does not exist.

---

## 4. Dataset Upload

### `POST /api/sites/upload`
- **Purpose:** Upload a spatial dataset (`.csv`, `.json`, or `.geojson`), validate coordinates & measurements, skip duplicate sites, persist valid rows to `sites`, and insert initial `analysis_results` scores.
- **Request Headers:** `Content-Type: multipart/form-data`
- **Form Field:** `file` (`UploadFile`, max `5 MB`, UTF-8)
- **Validation Rules:**
  - Extension must be `.csv`, `.json`, or `.geojson`.
  - Required fields: `site_name`, `latitude`, `longitude`, `area_sqm`, `solar_irradiance_kwh`, `grid_distance_km`, `slope_degrees`, `road_distance_km`.
  - All numeric values must be finite (no `NaN` or `Infinity`).
  - `latitude ∈ [-90, 90]`, `longitude ∈ [-180, 180]`, `slope_degrees ∈ [0, 90]`, non-negative `area_sqm`, `solar_irradiance_kwh`, `grid_distance_km`, `road_distance_km`.
- **Database Operations:** Inserts `Site` + `AnalysisResult` rows inside a single transaction and invalidates `api_cache`.
- **Response (`200 OK`):**
```json
{
  "message": "Processed 3 records: 1 inserted, 1 duplicates skipped, 1 invalid.",
  "inserted": 1,
  "skipped_duplicates": 1,
  "invalid_rows": 1,
  "errors": [
    "Row 3: latitude 95.0 out of range [-90, 90]"
  ]
}
```
- **Errors:** `400 Bad Request` (invalid extension, empty file, invalid UTF-8/JSON, missing CSV headers), `413 Payload Too Large` (`> 5 MB`).

---

## 5. Site Analysis

### `POST /api/analyze`
- **Purpose:** Recalculate suitability scores for all sites in `sites` using custom weights and insert a new `analysis_results` audit snapshot. Invalidates `api_cache`.
- **Request Body:**
```json
{
  "weights": {
    "solar": 0.50,
    "area": 0.20,
    "grid": 0.15,
    "slope": 0.10,
    "infrastructure": 0.05
  }
}
```
- **Validation Rules:**
  - Each weight must be in `[0, 1]`.
  - Sum of all 5 weights must equal `1.0` (`±0.001` tolerance).
- **Response (`200 OK`):**
```json
{
  "message": "Successfully recalculated scores for 50 sites.",
  "sites_updated": 50,
  "weights_used": {
    "solar": 0.5,
    "area": 0.2,
    "grid": 0.15,
    "slope": 0.1,
    "infrastructure": 0.05
  },
  "top_site": {
    "site_id": 9,
    "site_name": "Sulur Airbase Adjacent",
    "total_suitability_score": 100.0,
    "score_category": "Excellent"
  }
}
```
- **Errors:** `422 Unprocessable Entity` when weights are out of `[0, 1]` or do not sum to `1.0`.

---

## 6. Statistics

### `GET /api/statistics`
- **Purpose:** Return aggregated statistics across all sites' latest scores (cached for 60s via `TTLCache`, invalidated on `/api/analyze` and `/api/sites/upload`).
- **Response (`200 OK`):**
```json
{
  "total_sites": 50,
  "avg_total_score": 89.52,
  "min_total_score": 37.44,
  "max_total_score": 100.0,
  "std_dev_score": 15.32,
  "avg_solar_score": 96.56,
  "avg_area_score": 83.87,
  "avg_grid_score": 83.98,
  "avg_slope_score": 93.61,
  "avg_infra_score": 78.31,
  "score_distribution": {
    "excellent": 43,
    "good": 3,
    "fair": 2,
    "poor": 2,
    "very_poor": 0
  },
  "top_land_types": [
    { "land_type": "Wasteland", "avg_score": 99.47, "count": 2 }
  ],
  "last_analysis": "2026-11-26T13:44:03"
}
```

---

## 7. Export

### `GET /api/export`
- **Purpose:** Export all sites with their latest scores as downloadable CSV or JSON.
- **Query Parameters:**
  - `format` (`string`, default `csv`, pattern `^(csv|json)$`)
  - `min_score` (`float`, optional, `0 <= x <= 100`)
- **Security:** CSV string fields (`site_name`, `land_type`, `region`) are sanitized via `_safe_csv_cell()` to prevent spreadsheet formula injection (`=`, `+`, `-`, `@`).
- **Response (`200 OK`):**
  - `format=csv`: `Content-Type: text/csv`, `Content-Disposition: attachment; filename=solar_sites_<timestamp>.csv`
  - `format=json`: `Content-Type: application/json`, `Content-Disposition: attachment; filename=solar_sites_<timestamp>.json`
