# SolarAnalyzer — Development Roadmap

---

## Short-Term Improvements (1–2 Weeks)

| Improvement | Existing Limitation | Proposed Change & Technical Implementation | Expected Benefit | Priority | Complexity |
|---|---|---|---|---|---|
| **Backend Server-Side Text & Metric Filters** | Extended filters (`minIrradiance`, `minArea`, `maxGridDistance`, `maxSlope`, `search`) run client-side on the fetched page | Add optional query params (`q`, `min_irradiance`, `min_area`, `max_grid_km`, `max_slope_deg`) to `GET /api/sites` in `sites.py` | Accurate filtering across >500 paginated records | High | Low |
| **Async Test Fixture Cleanup** | `pytest-asyncio` emits 1 `BlockingPortal` warning via `TestClient` | Configure `asyncio_default_fixture_loop_scope = function` in `pytest.ini` or use `httpx.AsyncClient` | Zero test suite warnings | Low | Low |
| **TypeScript Migration (Frontend)** | Frontend uses plain JS (`stores/`, `utils/`, `services/`) | Gradually adopt `.ts` + `vue-tsc` for `utils/`, `services/api.js`, and `stores/sites.js` | Compile-time API contract safety | Medium | Medium |

---

## Medium-Term Improvements (1–2 Months)

| Improvement | Existing Limitation | Proposed Change & Technical Implementation | Expected Benefit | Priority | Complexity |
|---|---|---|---|---|---|
| **JWT Authentication & RBAC** | No user accounts or role permissions | Add OAuth2/JWT auth (`python-jose`, `passlib`) with `Admin` and `Planner` roles and per-user analysis history | Multi-tenant enterprise readiness | High | Medium |
| **PostGIS Spatial Engine** | Coordinates stored as `DECIMAL(10,7)`; polygon filtering is client-side | Migrate spatial tables to PostgreSQL + PostGIS (`POINT` geometry + `GIST` index) using `ST_Contains` and `ST_MakeEnvelope` | Sub-50ms spatial queries for 100k+ sites | High | Medium |
| **Redis Shared Cache & Rate Limiting** | `TTLCache` is process-local; no API rate limiting | Replace `TTLCache` with Redis and add `slowapi` rate limits on `/api/analyze` and `/api/sites/upload` | Multi-worker horizontal scaling & abuse protection | Medium | Medium |

---

## Long-Term Improvements (3–6 Months)

| Improvement | Existing Limitation | Proposed Change & Technical Implementation | Expected Benefit | Priority | Complexity |
|---|---|---|---|---|---|
| **Live Solar Resource API Integration** | Irradiance values are static CSV inputs | Integrate NASA POWER / PVGIS APIs via Celery background workers to enrich uploaded coordinates automatically | Real-world bankable irradiance & seasonal yield estimates | High | High |
| **Vector Tiles (MVT) for 10,000+ Sites** | GeoJSON/circle markers degrade browser FPS above ~5,000 points | Serve Mapbox Vector Tiles from PostGIS (`ST_AsMVT`) rendered on MapLibre/Leaflet | Smooth rendering at national scale | Medium | High |
| **Cloud CI/CD Deployment Pipeline** | CI runs tests/builds only; no automated cloud deploy | Add Docker build/push to ECR + ECS/RDS Terraform deployment in `.github/workflows/` | Automated staging & production releases | Medium | High |
