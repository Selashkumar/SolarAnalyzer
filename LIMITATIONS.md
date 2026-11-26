# SolarAnalyzer — Known Limitations & Future Improvements

---

## 1. Current Functional Limitations

- **No Authentication / RBAC:** The application is designed as a single-tenant assessment prototype and does not implement user login, JWT tokens, or role-based access control. The `SK / Selash Kumar` profile badge in the sidebar is a static UI profile element.
- **Single-Region Sample Dataset:** The bundled `solar_sites_data.csv` dataset covers 50 candidate sites in Tamil Nadu, India. While `POST /api/sites/upload` accepts sites from any global coordinates, the initial map center defaults to `[11.02, 77.18]`.
- **Simplified Capacity Estimation:** `estimateSolarCapacity()` uses fixed planning heuristics (50% ground coverage ratio, `100 W/m²`, `1.7 m²` per `350W` panel, `1.5 kW/home`) and does not model shading, inverter losses, or seasonal irradiance curves.

---

## 2. Technical & Spatial Limitations

- **Configured Thresholds vs. Site Yield Models:** The 5-factor scoring thresholds (`>= 5.5 kWh/m²/day`, `>= 50,000 m²`, etc.) are configured business rules from `Scoring_Calculation_Reference.md`, not bankable P50/P90 energy-yield simulations.
- **Spherical Approximation for Polygon Area:** `calculateGeodesicAreaSqm()` uses a spherical Earth model (`R = 6,371,008.8 m`) on WGS84 coordinates (`EPSG:4326`), which is significantly more accurate than planar degree math but differs slightly (~0.3%) from ellipsoidal geodesic calculations on very large regions.
- **MySQL Spatial Indexing:** Coordinates are stored as indexed `DECIMAL(10, 7)` columns rather than native `POINT` / PostGIS geometries, so polygon filtering is executed client-side on the loaded site list rather than via database-level `ST_Contains`.

---

## 3. Security Considerations

- **No Rate Limiting or Auth Middleware:** Publicly deploying the API without an API gateway or rate limiter would leave `POST /api/analyze` and `POST /api/sites/upload` open to abuse.
- **In-Memory Cache Scope:** `TTLCache` is process-local; if scaled to multiple Uvicorn workers, cache invalidation would need a shared store (e.g., Redis).

---

## 4. Performance Considerations

- **Synchronous Batch Scoring:** `POST /api/analyze` recalculates all sites synchronously in a single request. For 50–500 sites this completes in milliseconds, but for 10,000+ sites it should be offloaded to a background worker (e.g., Celery + Redis).
- **Client-Side Map Rendering Limit:** `GET /api/sites` defaults to `limit=50` (max `500`). Displaying 10,000+ markers in the browser would require server-side bounding-box queries (`BBOX`) and vector tiles (MVT).

---

## 5. Deployment Limitations

- **Docker Runtime Not Executed Locally:** `docker-compose.yml` and both `Dockerfile`s have been statically reviewed and path-corrected, but `docker-compose up --build` has **not** been executed in this environment because Docker Desktop is not installed on the host.
- **Development CORS Origins:** `ALLOWED_ORIGINS` in `backend/app/config.py` defaults to localhost development ports and must be overridden via `.env` for production domains.

---

## 6. Future Improvements

1. **PostgreSQL + PostGIS:** Migrate spatial queries (`ST_Contains`, `ST_Distance`, `ST_MakeEnvelope`) to PostGIS with `GIST` spatial indexes.
2. **Authentication & Audit Logs:** Add OAuth2 / JWT authentication and per-user analysis history.
3. **Async Worker Queue:** Offload batch scoring and large dataset imports (`> 5,000` rows) to Celery + Redis.
4. **Live Solar Resource APIs:** Integrate NASA POWER or PVGIS irradiance APIs for dynamic site enrichment.
5. **Docker & Cloud Deployment Verification:** Verify `docker-compose up --build` in a Docker-enabled CI runner or staging environment.
