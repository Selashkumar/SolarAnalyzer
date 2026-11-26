"""
GET /api/sites — List all sites with suitability scores
GET /api/sites/{id} — Get detailed info for a single site
POST /api/sites/upload — Upload CSV or GeoJSON/JSON spatial dataset
"""
import csv
import io
import json
import math
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.site import AnalysisResult, Site
from ..schemas.site import (
    PaginatedSites,
    ScoreBreakdown,
    SiteDetail,
    SiteListItem,
    UploadResponse,
)
from ..services.cache import api_cache
from ..services.queries import get_latest_result_subquery, get_score_category
from ..services.scoring import ScoreWeights, SuitabilityCalculator

router = APIRouter(prefix="/api/sites", tags=["Sites"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB upload cap
REQUIRED_FIELDS = {
    "site_name",
    "latitude",
    "longitude",
    "area_sqm",
    "solar_irradiance_kwh",
    "grid_distance_km",
    "slope_degrees",
    "road_distance_km",
}


def _validate_and_parse_row(raw: dict, row_num: int) -> dict:
    """Validate spatial coordinates and physical measurements for a single imported site."""
    missing = [f for f in REQUIRED_FIELDS if raw.get(f) is None or str(raw.get(f)).strip() == ""]
    if missing:
        raise ValueError(f"Row {row_num}: missing required field(s): {', '.join(sorted(missing))}")

    site_name = str(raw["site_name"]).strip()
    if not site_name or len(site_name) > 255:
        raise ValueError(f"Row {row_num}: site_name must be 1–255 characters")

    try:
        lat = float(raw["latitude"])
        lon = float(raw["longitude"])
        area_sqm = int(float(raw["area_sqm"]))
        solar = float(raw["solar_irradiance_kwh"])
        grid_km = float(raw["grid_distance_km"])
        slope_deg = float(raw["slope_degrees"])
        road_km = float(raw["road_distance_km"])
        elevation_m = int(float(raw.get("elevation_m") or 0))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Row {row_num}: invalid numeric value ({exc})") from exc

    if not all(math.isfinite(v) for v in (lat, lon, solar, grid_km, slope_deg, road_km)):
        raise ValueError(f"Row {row_num}: numeric fields must be finite (no NaN or Infinity)")
    if not (-90.0 <= lat <= 90.0):
        raise ValueError(f"Row {row_num}: latitude {lat} out of range [-90, 90]")
    if not (-180.0 <= lon <= 180.0):
        raise ValueError(f"Row {row_num}: longitude {lon} out of range [-180, 180]")
    if area_sqm < 0 or solar < 0 or grid_km < 0 or road_km < 0:
        raise ValueError(f"Row {row_num}: area, solar, grid, and road distances must be non-negative")
    if not (0.0 <= slope_deg <= 90.0):
        raise ValueError(f"Row {row_num}: slope_degrees {slope_deg} out of range [0, 90]")

    return {
        "site_name": site_name,
        "latitude": lat,
        "longitude": lon,
        "area_sqm": area_sqm,
        "solar_irradiance_kwh": solar,
        "grid_distance_km": grid_km,
        "slope_degrees": slope_deg,
        "road_distance_km": road_km,
        "elevation_m": elevation_m,
        "land_type": str(raw.get("land_type") or "Open Land").strip()[:50],
        "region": str(raw.get("region") or "Unknown").strip()[:100],
    }


@router.get("", response_model=PaginatedSites, summary="List all sites")
def list_sites(
    min_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum suitability score"),
    max_score: Optional[float] = Query(None, ge=0, le=100, description="Maximum suitability score"),
    land_type: Optional[str] = Query(None, description="Filter by land type"),
    region: Optional[str] = Query(None, description="Filter by region"),
    sort_by: str = Query("total_suitability_score", description="Sort field"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$", description="Sort direction"),
    limit: int = Query(50, ge=1, le=500, description="Results per page"),
    offset: int = Query(0, ge=0, description="Results to skip"),
    db: Session = Depends(get_db),
):
    """Returns all sites with basic information and latest suitability scores."""
    latest_subq = get_latest_result_subquery(db)

    query = (
        db.query(Site, latest_subq)
        .outerjoin(latest_subq, (Site.site_id == latest_subq.c.site_id) & (latest_subq.c.rn == 1))
    )

    if min_score is not None:
        query = query.filter(latest_subq.c.total_suitability_score >= min_score)
    if max_score is not None:
        query = query.filter(latest_subq.c.total_suitability_score <= max_score)
    if land_type:
        query = query.filter(Site.land_type.ilike(f"%{land_type}%"))
    if region:
        query = query.filter(Site.region.ilike(f"%{region}%"))

    total = query.count()

    sort_map = {
        "total_suitability_score": latest_subq.c.total_suitability_score,
        "area_sqm": Site.area_sqm,
        "solar_irradiance_kwh": Site.solar_irradiance_kwh,
        "grid_distance_km": Site.grid_distance_km,
        "slope_degrees": Site.slope_degrees,
        "road_distance_km": Site.road_distance_km,
        "site_name": Site.site_name,
    }
    order_col = sort_map.get(sort_by, latest_subq.c.total_suitability_score)
    query = query.order_by(desc(order_col) if sort_order == "desc" else order_col)
    results = query.offset(offset).limit(limit).all()

    items = []
    for site, *result_cols in results:
        score = None
        analysis_ts = None
        if result_cols and result_cols[6] is not None:
            score = float(result_cols[6])
            analysis_ts = result_cols[7]

        items.append(
            SiteListItem(
                site_id=site.site_id,
                site_name=site.site_name,
                latitude=float(site.latitude),
                longitude=float(site.longitude),
                area_sqm=site.area_sqm,
                solar_irradiance_kwh=float(site.solar_irradiance_kwh),
                grid_distance_km=float(site.grid_distance_km),
                slope_degrees=float(site.slope_degrees),
                road_distance_km=float(site.road_distance_km),
                elevation_m=site.elevation_m,
                land_type=site.land_type,
                region=site.region,
                total_suitability_score=score,
                score_category=get_score_category(score),
                analysis_timestamp=analysis_ts,
            )
        )

    return PaginatedSites(total=total, limit=limit, offset=offset, items=items)


@router.post("/upload", response_model=UploadResponse, summary="Upload CSV or GeoJSON/JSON spatial dataset")
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Upload and persist a spatial dataset (.csv, .json, or .geojson) into MySQL.
    Validates coordinates and measurements, skips duplicate sites, and computes initial suitability scores.
    """
    filename = (file.filename or "").lower()
    if not filename.endswith((".csv", ".json", ".geojson")):
        raise HTTPException(status_code=400, detail="Only .csv, .json, or .geojson files are supported.")

    raw_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds the 5 MB size limit.")
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded.")

    records: list[dict] = []
    if filename.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise HTTPException(status_code=400, detail="CSV file has no header row.")
        missing_cols = REQUIRED_FIELDS - {col.strip() for col in reader.fieldnames}
        if missing_cols:
            raise HTTPException(
                status_code=400,
                detail=f"CSV missing required columns: {', '.join(sorted(missing_cols))}",
            )
        records = list(reader)
    else:
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON format: {exc}") from exc

        if isinstance(payload, dict) and payload.get("type") == "FeatureCollection":
            for feat in payload.get("features", []):
                props = dict(feat.get("properties") or {})
                coords = (feat.get("geometry") or {}).get("coordinates") or []
                if len(coords) >= 2:
                    props.setdefault("longitude", coords[0])
                    props.setdefault("latitude", coords[1])
                records.append(props)
        elif isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict) and isinstance(payload.get("data"), list):
            records = payload["data"]
        else:
            raise HTTPException(status_code=400, detail="JSON must be a list of site objects or a GeoJSON FeatureCollection.")

    if not records:
        raise HTTPException(status_code=400, detail="No site records found in uploaded file.")

    # Existing site lookup for duplicate detection (normalized name + rounded coordinates)
    existing_keys = {
        (s.site_name.strip().lower(), round(float(s.latitude), 4), round(float(s.longitude), 4))
        for s in db.query(Site.site_name, Site.latitude, Site.longitude).all()
    }

    calculator = SuitabilityCalculator()
    weights_snapshot = ScoreWeights().to_snapshot()

    inserted = 0
    skipped_duplicates = 0
    invalid_rows = 0
    errors: list[str] = []

    for idx, raw_row in enumerate(records, start=1):
        try:
            parsed = _validate_and_parse_row(raw_row, idx)
        except ValueError as exc:
            invalid_rows += 1
            if len(errors) < 10:
                errors.append(str(exc))
            continue

        dup_key = (parsed["site_name"].lower(), round(parsed["latitude"], 4), round(parsed["longitude"], 4))
        if dup_key in existing_keys:
            skipped_duplicates += 1
            continue
        existing_keys.add(dup_key)

        site = Site(**parsed)
        db.add(site)
        db.flush()

        scores = calculator.calculate(
            solar_irradiance_kwh=parsed["solar_irradiance_kwh"],
            area_sqm=parsed["area_sqm"],
            grid_distance_km=parsed["grid_distance_km"],
            slope_degrees=parsed["slope_degrees"],
            road_distance_km=parsed["road_distance_km"],
        )
        db.add(
            AnalysisResult(
                site_id=site.site_id,
                solar_irradiance_score=scores.solar_irradiance_score,
                area_score=scores.area_score,
                grid_distance_score=scores.grid_distance_score,
                slope_score=scores.slope_score,
                infrastructure_score=scores.infrastructure_score,
                total_suitability_score=scores.total_suitability_score,
                parameters_snapshot=weights_snapshot,
            )
        )
        inserted += 1

    db.commit()
    api_cache.invalidate_all()

    return UploadResponse(
        message=f"Processed {len(records)} records: {inserted} inserted, {skipped_duplicates} duplicates skipped, {invalid_rows} invalid.",
        inserted=inserted,
        skipped_duplicates=skipped_duplicates,
        invalid_rows=invalid_rows,
        errors=errors,
    )


@router.get("/{site_id}", response_model=SiteDetail, summary="Get site details")
def get_site(site_id: int, db: Session = Depends(get_db)):
    """Returns full detail for a specific site including score breakdown."""
    site = db.query(Site).filter(Site.site_id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail=f"Site with ID {site_id} not found.")

    latest = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.site_id == site_id)
        .order_by(desc(AnalysisResult.analysis_timestamp), desc(AnalysisResult.result_id))
        .first()
    )

    score_breakdown = None
    total_score = None
    score_category = None
    analysis_ts = None
    params_snapshot = None

    if latest:
        score_breakdown = ScoreBreakdown(
            solar_irradiance_score=float(latest.solar_irradiance_score),
            area_score=float(latest.area_score),
            grid_distance_score=float(latest.grid_distance_score),
            slope_score=float(latest.slope_score),
            infrastructure_score=float(latest.infrastructure_score),
        )
        total_score = float(latest.total_suitability_score)
        score_category = get_score_category(total_score)
        analysis_ts = latest.analysis_timestamp
        params_snapshot = latest.parameters_snapshot

    return SiteDetail(
        site_id=site.site_id,
        site_name=site.site_name,
        latitude=float(site.latitude),
        longitude=float(site.longitude),
        area_sqm=site.area_sqm,
        solar_irradiance_kwh=float(site.solar_irradiance_kwh),
        grid_distance_km=float(site.grid_distance_km),
        slope_degrees=float(site.slope_degrees),
        road_distance_km=float(site.road_distance_km),
        elevation_m=site.elevation_m,
        land_type=site.land_type,
        region=site.region,
        score_breakdown=score_breakdown,
        total_suitability_score=total_score,
        score_category=score_category,
        analysis_timestamp=analysis_ts,
        parameters_snapshot=params_snapshot,
    )
