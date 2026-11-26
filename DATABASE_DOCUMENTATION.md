# SolarAnalyzer — Database Documentation

**Database Engine:** MySQL 8.0+ (`InnoDB`, `utf8mb4_unicode_ci`)  
**Database Name:** `solar_site_analyzer`  
**Schema File:** [database_schema.sql](./database_schema.sql)  
**Seeder Script:** [backend/scripts/load_data.py](./backend/scripts/load_data.py)

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    sites ||--o{ analysis_results : "site_id (CASCADE)"
    sites {
        INT site_id PK
        VARCHAR_255 site_name
        DECIMAL_10_7 latitude
        DECIMAL_10_7 longitude
        INT area_sqm
        DECIMAL_4_2 solar_irradiance_kwh
        DECIMAL_5_2 grid_distance_km
        DECIMAL_4_2 slope_degrees
        DECIMAL_5_2 road_distance_km
        INT elevation_m
        VARCHAR_50 land_type
        VARCHAR_100 region
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }
    analysis_parameters {
        INT param_id PK
        VARCHAR_100 parameter_name UK
        DECIMAL_4_3 weight_value
        TEXT description
        BOOLEAN is_active
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }
    analysis_results {
        INT result_id PK
        INT site_id FK
        DECIMAL_5_2 solar_irradiance_score
        DECIMAL_5_2 area_score
        DECIMAL_5_2 grid_distance_score
        DECIMAL_5_2 slope_score
        DECIMAL_5_2 infrastructure_score
        DECIMAL_5_2 total_suitability_score
        TIMESTAMP analysis_timestamp
        JSON parameters_snapshot
    }
```

---

## 2. Tables & Columns

### `sites`
Stores spatial coordinates and physical measurements for candidate solar sites.

| Column | Type | Constraints | Purpose |
|---|---|---|---|
| `site_id` | `INT` | `PRIMARY KEY AUTO_INCREMENT` | Unique site identifier |
| `site_name` | `VARCHAR(255)` | `NOT NULL` | Human-readable site name |
| `latitude` | `DECIMAL(10, 7)` | `NOT NULL`, `INDEX idx_latitude` | WGS84 latitude (`-90` to `90`) |
| `longitude` | `DECIMAL(10, 7)` | `NOT NULL`, `INDEX idx_longitude` | WGS84 longitude (`-180` to `180`) |
| `area_sqm` | `INT` | `NOT NULL` | Contiguous land area in `m²` |
| `solar_irradiance_kwh` | `DECIMAL(4, 2)` | `NOT NULL` | Average daily irradiance (`kWh/m²/day`) |
| `grid_distance_km` | `DECIMAL(5, 2)` | `NOT NULL` | Distance to nearest power grid (`km`) |
| `slope_degrees` | `DECIMAL(4, 2)` | `NOT NULL` | Terrain slope (`degrees`) |
| `road_distance_km` | `DECIMAL(5, 2)` | `NOT NULL` | Distance to nearest road (`km`) |
| `elevation_m` | `INT` | `NOT NULL` | Elevation above sea level (`m`) |
| `land_type` | `VARCHAR(50)` | `NOT NULL`, `INDEX idx_land_type` | Land classification |
| `region` | `VARCHAR(100)` | `NOT NULL`, `INDEX idx_region` | Geographic region |
| `created_at` / `updated_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Audit timestamps |

### `analysis_parameters`
Stores configurable default weights (`0.35`, `0.25`, `0.20`, `0.15`, `0.05`) with `UNIQUE (parameter_name)` and `CHECK (weight_value >= 0 AND weight_value <= 1)`.

### `analysis_results`
Stores computed suitability scores for each site and keeps historical snapshots across recalculations.
- **Foreign Key:** `site_id REFERENCES sites(site_id) ON DELETE CASCADE`
- **Indexes:** `idx_total_score`, `idx_site_id`, `idx_analysis_timestamp`
- **JSON Snapshot:** `parameters_snapshot` stores `{"solar_weight": ..., "area_weight": ..., "grid_weight": ..., "slope_weight": ..., "infra_weight": ...}`

---

## 3. Views, Stored Procedures & Functions

Defined in `database_schema.sql`:
- **`sites_with_scores` (VIEW):** Joins `sites` with the latest row per `site_id` from `analysis_results` using `ROW_NUMBER()`.
- **`calculate_suitability_scores()` (PROCEDURE):** Cursor-based MySQL procedure that reads `analysis_parameters` and inserts `analysis_results`.
- **`get_site_rank(p_site_id)` (FUNCTION):** Deterministic SQL function returning a site's 1-based rank.

---

## 4. Initialization & Seeding

```powershell
# 1. Create database & schema
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS solar_site_analyzer;"
Get-Content .\database_schema.sql | mysql -u root -p solar_site_analyzer

# 2. Seed 50 sites from solar_sites_data.csv & compute initial scores
cd backend
.\venv\Scripts\python.exe scripts\load_data.py
```
