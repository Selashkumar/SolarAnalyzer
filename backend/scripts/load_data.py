"""
Data Seeder Script
------------------
Loads solar_sites_data.csv into MySQL and calculates initial suitability scores.

Usage:
    python scripts/load_data.py

Requires:
    - MySQL running (see .env file)
    - Virtual environment activated
    - pip install -r requirements.txt
"""
import sys
import os
import csv
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import SessionLocal, engine, Base
from app.models.site import Site, AnalysisResult, AnalysisParameter
from app.services.scoring import SuitabilityCalculator, ScoreWeights

# CSV file path (supports both Docker /app/solar_sites_data.csv and local repo root)
_DOCKER_CSV = Path(__file__).parent.parent / "solar_sites_data.csv"
_LOCAL_CSV = Path(__file__).parent.parent.parent / "solar_sites_data.csv"
CSV_PATH = _DOCKER_CSV if _DOCKER_CSV.exists() else _LOCAL_CSV


def create_tables():
    """Create all database tables from ORM models."""
    print("📋 Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("   ✅ Tables created")


def seed_parameters(db):
    """Insert default analysis weight parameters if not already present."""
    existing = db.query(AnalysisParameter).count()
    if existing > 0:
        print("   ⚠️  Analysis parameters already exist, skipping.")
        return

    defaults = [
        AnalysisParameter(
            parameter_name="solar_irradiance_weight",
            weight_value=0.35,
            description="Weight for solar irradiance in suitability calculation",
            is_active=True,
        ),
        AnalysisParameter(
            parameter_name="area_weight",
            weight_value=0.25,
            description="Weight for available land area in suitability calculation",
            is_active=True,
        ),
        AnalysisParameter(
            parameter_name="grid_distance_weight",
            weight_value=0.20,
            description="Weight for distance to power grid in suitability calculation",
            is_active=True,
        ),
        AnalysisParameter(
            parameter_name="slope_weight",
            weight_value=0.15,
            description="Weight for terrain slope in suitability calculation",
            is_active=True,
        ),
        AnalysisParameter(
            parameter_name="infrastructure_weight",
            weight_value=0.05,
            description="Weight for road/infrastructure proximity in suitability calculation",
            is_active=True,
        ),
    ]
    db.add_all(defaults)
    db.commit()
    print(f"   ✅ Inserted {len(defaults)} default analysis parameters")


def load_sites(db) -> list:
    """Load sites from CSV file into the sites table."""
    if not CSV_PATH.exists():
        print(f"   ❌ CSV file not found: {CSV_PATH}")
        sys.exit(1)

    existing = db.query(Site).count()
    if existing > 0:
        print(f"   ⚠️  {existing} sites already in database. Skipping site load.")
        return db.query(Site).all()

    sites_loaded = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            site = Site(
                site_id=int(row["site_id"]),
                site_name=row["site_name"].strip(),
                latitude=float(row["latitude"]),
                longitude=float(row["longitude"]),
                area_sqm=int(row["area_sqm"]),
                solar_irradiance_kwh=float(row["solar_irradiance_kwh"]),
                grid_distance_km=float(row["grid_distance_km"]),
                slope_degrees=float(row["slope_degrees"]),
                road_distance_km=float(row["road_distance_km"]),
                elevation_m=int(row["elevation_m"]),
                land_type=row["land_type"].strip(),
                region=row["region"].strip(),
            )
            db.add(site)
            sites_loaded.append(site)

    db.commit()
    print(f"   ✅ Loaded {len(sites_loaded)} sites from CSV")
    return sites_loaded


def calculate_initial_scores(db, sites: list):
    """Calculate and store initial suitability scores using default weights."""
    # Check if scores already exist
    existing_scores = db.query(AnalysisResult).count()
    if existing_scores > 0:
        print(f"   ⚠️  {existing_scores} analysis results already exist. Skipping score calculation.")
        return

    calculator = SuitabilityCalculator()
    weights_snapshot = {
        "solar_weight": 0.35,
        "area_weight": 0.25,
        "grid_weight": 0.20,
        "slope_weight": 0.15,
        "infra_weight": 0.05,
    }

    results = []
    for site in sites:
        scores = calculator.calculate(
            solar_irradiance_kwh=float(site.solar_irradiance_kwh),
            area_sqm=float(site.area_sqm),
            grid_distance_km=float(site.grid_distance_km),
            slope_degrees=float(site.slope_degrees),
            road_distance_km=float(site.road_distance_km),
        )
        result = AnalysisResult(
            site_id=site.site_id,
            solar_irradiance_score=scores.solar_irradiance_score,
            area_score=scores.area_score,
            grid_distance_score=scores.grid_distance_score,
            slope_score=scores.slope_score,
            infrastructure_score=scores.infrastructure_score,
            total_suitability_score=scores.total_suitability_score,
            parameters_snapshot=weights_snapshot,
        )
        results.append(result)

    db.add_all(results)
    db.commit()

    # Print top 5
    top5 = sorted(results, key=lambda r: r.total_suitability_score, reverse=True)[:5]
    print(f"   ✅ Calculated scores for {len(results)} sites")
    print("\n   🏆 Top 5 Sites:")
    for i, r in enumerate(top5, 1):
        site = next(s for s in sites if s.site_id == r.site_id)
        print(f"      {i}. {site.site_name}: {r.total_suitability_score:.2f}")


def main():
    print("\n🌞 Solar Site Analyzer — Data Seeder")
    print("=" * 45)

    create_tables()

    db = SessionLocal()
    try:
        print("\n📊 Loading analysis parameters...")
        seed_parameters(db)

        print("\n🗺️  Loading site data...")
        sites = load_sites(db)

        print("\n🧮 Calculating initial suitability scores...")
        calculate_initial_scores(db, sites)

        print("\n✅ Database seeding complete!")
        print("   Run the backend server: uvicorn app.main:app --reload")
        print("   API docs available at: http://localhost:8000/docs\n")

    except Exception as e:
        print(f"\n❌ Error during seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
