"""
Integration Tests for FastAPI Endpoints
---------------------------------------
Uses an isolated in-memory SQLite database (with StaticPool) so tests run
deterministically without mutating the production MySQL database.
"""
import io
import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.site import Site
from app.services.cache import api_cache


SQLALCHEMY_TEST_URL = "sqlite://"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_test_db():
    """Create fresh tables and reset cache before each test."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    api_cache.invalidate_all()
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


def _seed_sample_sites(db):
    sites = [
        Site(
            site_name="Sulur Airbase Adjacent",
            latitude=11.0244,
            longitude=77.1686,
            area_sqm=95000,
            solar_irradiance_kwh=6.2,
            grid_distance_km=0.5,
            slope_degrees=0.8,
            road_distance_km=0.2,
            elevation_m=405,
            land_type="Open Land",
            region="Tamil Nadu",
        ),
        Site(
            site_name="Coimbatore Tech Park",
            latitude=11.0168,
            longitude=76.9558,
            area_sqm=28000,
            solar_irradiance_kwh=5.4,
            grid_distance_km=1.5,
            slope_degrees=2.8,
            road_distance_km=0.4,
            elevation_m=415,
            land_type="Industrial",
            region="Tamil Nadu",
        ),
        Site(
            site_name="Sathyamangalam Hills",
            latitude=11.5089,
            longitude=77.2361,
            area_sqm=18000,
            solar_irradiance_kwh=4.8,
            grid_distance_km=15.2,
            slope_degrees=18.5,
            road_distance_km=5.5,
            elevation_m=825,
            land_type="Hilly",
            region="Tamil Nadu",
        ),
    ]
    db.add_all(sites)
    db.commit()


class TestSitesAndAnalysisAPI:
    def test_health_endpoint(self, client):
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json() == {"status": "healthy"}

    def test_empty_dataset_responses(self, client):
        sites_res = client.get("/api/sites")
        assert sites_res.status_code == 200
        assert sites_res.json()["total"] == 0

        stats_res = client.get("/api/statistics")
        assert stats_res.status_code == 200
        assert stats_res.json()["total_sites"] == 0

    def test_analyze_and_score_consistency(self, client):
        db = TestingSessionLocal()
        _seed_sample_sites(db)
        db.close()

        # Trigger analysis with default weights
        res = client.post("/api/analyze", json={})
        assert res.status_code == 200
        body = res.json()
        assert body["sites_updated"] == 3
        assert body["top_site"]["site_name"] == "Sulur Airbase Adjacent"
        assert body["top_site"]["total_suitability_score"] == 100.0

        # Verify list endpoint returns true total_suitability_score (not infrastructure_score!)
        list_res = client.get("/api/sites")
        assert list_res.status_code == 200
        items = list_res.json()["items"]
        tech_park = next(i for i in items if i["site_name"] == "Coimbatore Tech Park")
        assert tech_park["total_suitability_score"] < 100.0

        # Verify detail endpoint matches list endpoint exactly
        detail_res = client.get(f"/api/sites/{tech_park['site_id']}")
        assert detail_res.status_code == 200
        assert detail_res.json()["total_suitability_score"] == tech_park["total_suitability_score"]

    def test_consecutive_analyze_tie_breaking(self, client):
        """Running analysis twice in the same second must reflect the latest weights."""
        db = TestingSessionLocal()
        _seed_sample_sites(db)
        db.close()

        client.post("/api/analyze", json={
            "weights": {"solar": 0.35, "area": 0.25, "grid": 0.20, "slope": 0.15, "infrastructure": 0.05}
        })
        res2 = client.post("/api/analyze", json={
            "weights": {"solar": 0.80, "area": 0.05, "grid": 0.05, "slope": 0.05, "infrastructure": 0.05}
        })
        assert res2.status_code == 200

        detail = client.get("/api/sites/2").json()
        assert detail["parameters_snapshot"]["solar_weight"] == 0.80

    def test_invalid_weights_rejected(self, client):
        res = client.post("/api/analyze", json={
            "weights": {"solar": 0.5, "area": 0.5, "grid": 0.5, "slope": 0.0, "infrastructure": 0.0}
        })
        assert res.status_code == 422

    def test_filtering_sorting_and_404(self, client):
        db = TestingSessionLocal()
        _seed_sample_sites(db)
        db.close()
        client.post("/api/analyze", json={})

        filtered = client.get("/api/sites?min_score=90&land_type=Open")
        assert filtered.status_code == 200
        assert filtered.json()["total"] == 1

        sorted_res = client.get("/api/sites?sort_by=grid_distance_km&sort_order=asc")
        assert sorted_res.status_code == 200
        assert sorted_res.json()["items"][0]["site_name"] == "Sulur Airbase Adjacent"

        not_found = client.get("/api/sites/9999")
        assert not_found.status_code == 404

    def test_statistics_and_export(self, client):
        db = TestingSessionLocal()
        _seed_sample_sites(db)
        db.close()
        client.post("/api/analyze", json={})

        stats = client.get("/api/statistics")
        assert stats.status_code == 200
        s_json = stats.json()
        assert s_json["total_sites"] == 3
        assert s_json["min_total_score"] is not None

        csv_res = client.get("/api/export?format=csv&min_score=50")
        assert csv_res.status_code == 200
        assert "text/csv" in csv_res.headers["content-type"]
        assert "Sulur Airbase Adjacent" in csv_res.text

        json_res = client.get("/api/export?format=json")
        assert json_res.status_code == 200
        assert json_res.json()["total_records"] == 3


class TestDatasetUploadAPI:
    def test_csv_upload_validation_and_duplicate_skip(self, client):
        csv_content = (
            "site_name,latitude,longitude,area_sqm,solar_irradiance_kwh,grid_distance_km,slope_degrees,road_distance_km,elevation_m,land_type,region\n"
            "Valid Site A,11.1000,77.1000,60000,5.8,1.2,2.0,0.4,350,Open Land,Tamil Nadu\n"
            "Valid Site A,11.1000,77.1000,60000,5.8,1.2,2.0,0.4,350,Open Land,Tamil Nadu\n"
            "Bad Coords,95.0000,77.1000,60000,5.8,1.2,2.0,0.4,350,Open Land,Tamil Nadu\n"
        )
        res = client.post(
            "/api/sites/upload",
            files={"file": ("sites.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["inserted"] == 1
        assert body["skipped_duplicates"] == 1
        assert body["invalid_rows"] == 1

    def test_geojson_upload(self, client):
        geojson = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [77.25, 11.15]},
                    "properties": {
                        "site_name": "GeoJSON Site",
                        "area_sqm": 55000,
                        "solar_irradiance_kwh": 5.9,
                        "grid_distance_km": 1.0,
                        "slope_degrees": 1.5,
                        "road_distance_km": 0.3,
                        "land_type": "Wasteland",
                        "region": "Tamil Nadu",
                    },
                }
            ],
        }
        res = client.post(
            "/api/sites/upload",
            files={"file": ("sites.geojson", io.BytesIO(json.dumps(geojson).encode("utf-8")), "application/geo+json")},
        )
        assert res.status_code == 200
        assert res.json()["inserted"] == 1

    def test_upload_rejects_unsupported_extension(self, client):
        res = client.post(
            "/api/sites/upload",
            files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
        )
        assert res.status_code == 400

    def test_upload_rejects_nan_and_negative_values(self, client):
        csv_content = (
            "site_name,latitude,longitude,area_sqm,solar_irradiance_kwh,grid_distance_km,slope_degrees,road_distance_km\n"
            "NaN Site,11.10,77.10,50000,nan,1.2,2.0,0.4\n"
            "Neg Grid,11.12,77.12,50000,5.5,-2.0,2.0,0.4\n"
        )
        res = client.post(
            "/api/sites/upload",
            files={"file": ("bad.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["inserted"] == 0
        assert body["invalid_rows"] == 2

    def test_cache_invalidation_after_analyze(self, client):
        db = TestingSessionLocal()
        _seed_sample_sites(db)
        db.close()

        client.post("/api/analyze", json={})
        stats1 = client.get("/api/statistics").json()

        client.post("/api/analyze", json={
            "weights": {"solar": 0.90, "area": 0.025, "grid": 0.025, "slope": 0.025, "infrastructure": 0.025}
        })
        stats2 = client.get("/api/statistics").json()
        assert stats1["avg_total_score"] != stats2["avg_total_score"]
