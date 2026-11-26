"""
POST /api/analyze — Recalculate suitability scores with custom weights
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.site import Site, AnalysisResult
from ..schemas.site import AnalyzeRequest, AnalyzeResponse, SiteListItem
from ..services.scoring import SuitabilityCalculator, ScoreWeights
from ..services.cache import api_cache

router = APIRouter(prefix="/api/analyze", tags=["Analysis"])


@router.post("", response_model=AnalyzeResponse, summary="Recalculate scores with custom weights")
def run_analysis(request: AnalyzeRequest, db: Session = Depends(get_db)):
    """
    Triggers a full recalculation of all site suitability scores using custom weights.

    **Request Body Example:**
    ```json
    {
        "weights": {
            "solar": 0.40,
            "area": 0.30,
            "grid": 0.15,
            "slope": 0.10,
            "infrastructure": 0.05
        }
    }
    ```

    **Weight Rules:**
    - Each weight must be between 0 and 1
    - All weights must sum to exactly 1.0 (tolerance: ±0.001)

    Returns updated top site and count of sites recalculated.
    """
    weights = request.weights

    # Build scoring calculator with user-specified weights
    score_weights = ScoreWeights(
        solar=weights.solar,
        area=weights.area,
        grid=weights.grid,
        slope=weights.slope,
        infrastructure=weights.infrastructure,
    )
    calculator = SuitabilityCalculator(weights=score_weights)
    weights_snapshot = score_weights.to_snapshot()

    # Recalculate scores for all sites
    sites = db.query(Site).all()
    new_results = []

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
        new_results.append((site, scores, result))

    # Bulk insert new analysis results
    if new_results:
        db.add_all([r for _, _, r in new_results])
        db.commit()
    api_cache.invalidate_all()

    # Find the top-scoring site after recalculation
    top_pair = max(new_results, key=lambda x: x[1].total_suitability_score, default=None)
    top_site = None
    if top_pair:
        top_site_obj, top_scores, _ = top_pair
        top_site = SiteListItem(
            site_id=top_site_obj.site_id,
            site_name=top_site_obj.site_name,
            latitude=float(top_site_obj.latitude),
            longitude=float(top_site_obj.longitude),
            area_sqm=top_site_obj.area_sqm,
            solar_irradiance_kwh=float(top_site_obj.solar_irradiance_kwh),
            grid_distance_km=float(top_site_obj.grid_distance_km),
            slope_degrees=float(top_site_obj.slope_degrees),
            road_distance_km=float(top_site_obj.road_distance_km),
            elevation_m=top_site_obj.elevation_m,
            land_type=top_site_obj.land_type,
            region=top_site_obj.region,
            total_suitability_score=top_scores.total_suitability_score,
            score_category=top_scores.category,
        )

    return AnalyzeResponse(
        message=f"Successfully recalculated scores for {len(sites)} sites.",
        sites_updated=len(sites),
        weights_used=weights,
        top_site=top_site,
    )
