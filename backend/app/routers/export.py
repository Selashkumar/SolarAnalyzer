"""
GET /api/export — Export sites data as CSV or JSON
"""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc
import csv
import io
from datetime import datetime
from typing import Optional

from ..database import get_db
from ..models.site import Site
from ..services.queries import get_latest_result_subquery

router = APIRouter(prefix="/api/export", tags=["Export"])


def get_sites_with_scores(db: Session, min_score: Optional[float] = None):
    """Fetch all sites with their latest scores, optionally filtered."""
    latest_subq = get_latest_result_subquery(db)

    query = (
        db.query(Site, latest_subq)
        .outerjoin(latest_subq, (Site.site_id == latest_subq.c.site_id) & (latest_subq.c.rn == 1))
        .order_by(desc(latest_subq.c.total_suitability_score))
    )

    if min_score is not None:
        query = query.filter(latest_subq.c.total_suitability_score >= min_score)

    return query.all()


def _safe_csv_cell(value):
    """Prevent CSV formula injection by prefixing cells starting with =, +, -, @."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


@router.get("", summary="Export sites data as CSV or JSON")
def export_data(
    format: str = Query("csv", pattern="^(csv|json)$", description="Export format: 'csv' or 'json'"),
    min_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum score filter"),
    db: Session = Depends(get_db),
):
    """
    Export all site data with suitability scores.

    - **format**: `csv` (default) or `json`
    - **min_score**: Only include sites with score >= this value

    Returns a downloadable file with timestamp in filename.
    """
    rows = get_sites_with_scores(db, min_score=min_score)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Build row dictionaries
    data = []
    for site, *result_cols in rows:
        solar_score = float(result_cols[1]) if result_cols and result_cols[1] is not None else None
        area_score = float(result_cols[2]) if result_cols and result_cols[2] is not None else None
        grid_score = float(result_cols[3]) if result_cols and result_cols[3] is not None else None
        slope_score = float(result_cols[4]) if result_cols and result_cols[4] is not None else None
        infra_score = float(result_cols[5]) if result_cols and result_cols[5] is not None else None
        score = float(result_cols[6]) if result_cols and result_cols[6] is not None else None

        data.append({
            "site_id": site.site_id,
            "site_name": _safe_csv_cell(site.site_name) if format == "csv" else site.site_name,
            "latitude": float(site.latitude),
            "longitude": float(site.longitude),
            "area_sqm": site.area_sqm,
            "solar_irradiance_kwh": float(site.solar_irradiance_kwh),
            "grid_distance_km": float(site.grid_distance_km),
            "slope_degrees": float(site.slope_degrees),
            "road_distance_km": float(site.road_distance_km),
            "elevation_m": site.elevation_m,
            "land_type": _safe_csv_cell(site.land_type) if format == "csv" else site.land_type,
            "region": _safe_csv_cell(site.region) if format == "csv" else site.region,
            "solar_score": solar_score,
            "area_score": area_score,
            "grid_score": grid_score,
            "slope_score": slope_score,
            "infrastructure_score": infra_score,
            "total_suitability_score": score,
        })

    if format == "csv":
        # Stream CSV response
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)

        output.seek(0)
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode("utf-8")),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=solar_sites_{timestamp}.csv"},
        )
    else:
        # Return JSON response
        return JSONResponse(
            content={
                "exported_at": timestamp,
                "total_records": len(data),
                "min_score_filter": min_score,
                "data": data,
            },
            headers={"Content-Disposition": f"attachment; filename=solar_sites_{timestamp}.json"},
        )
