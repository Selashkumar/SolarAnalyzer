"""
GET /api/statistics — Summary statistics across all analyzed sites
"""
import math
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, case

from ..database import get_db
from ..models.site import Site
from ..schemas.site import StatisticsResponse, ScoreDistribution
from ..services.cache import api_cache
from ..services.queries import get_latest_result_subquery

router = APIRouter(prefix="/api/statistics", tags=["Statistics"])


@router.get("", response_model=StatisticsResponse, summary="Get summary statistics")
def get_statistics(db: Session = Depends(get_db)):
    """
    Returns aggregated statistics across all sites with suitability scores.
    Uses a 60s TTL cache that is invalidated whenever scores or sites change.
    """
    cached = api_cache.get("statistics")
    if cached is not None:
        return cached

    total_sites = db.query(Site).count()
    latest_subq = get_latest_result_subquery(db)

    latest_only = db.query(latest_subq).filter(latest_subq.c.rn == 1).subquery()

    if db.query(func.count(latest_only.c.site_id)).scalar() == 0:
        resp = StatisticsResponse(total_sites=total_sites)
        api_cache.set("statistics", resp)
        return resp

    stats = db.query(
        func.avg(latest_only.c.total_suitability_score).label("avg_total"),
        func.min(latest_only.c.total_suitability_score).label("min_total"),
        func.max(latest_only.c.total_suitability_score).label("max_total"),
        func.avg(latest_only.c.solar_irradiance_score).label("avg_solar"),
        func.avg(latest_only.c.area_score).label("avg_area"),
        func.avg(latest_only.c.grid_distance_score).label("avg_grid"),
        func.avg(latest_only.c.slope_score).label("avg_slope"),
        func.avg(latest_only.c.infrastructure_score).label("avg_infra"),
        func.max(latest_only.c.analysis_timestamp).label("last_analysis"),
    ).first()

    # Compute population std dev portably across MySQL & SQLite
    scores_rows = db.query(latest_only.c.total_suitability_score).all()
    score_vals = [float(r[0]) for r in scores_rows if r[0] is not None]
    std_dev_val = None
    if score_vals:
        mean_val = sum(score_vals) / len(score_vals)
        variance = sum((x - mean_val) ** 2 for x in score_vals) / len(score_vals)
        std_dev_val = round(math.sqrt(variance), 2)

    dist = db.query(
        func.sum(case((latest_only.c.total_suitability_score >= 80, 1), else_=0)).label("excellent"),
        func.sum(case((
            (latest_only.c.total_suitability_score >= 60) &
            (latest_only.c.total_suitability_score < 80), 1), else_=0)).label("good"),
        func.sum(case((
            (latest_only.c.total_suitability_score >= 40) &
            (latest_only.c.total_suitability_score < 60), 1), else_=0)).label("fair"),
        func.sum(case((
            (latest_only.c.total_suitability_score >= 20) &
            (latest_only.c.total_suitability_score < 40), 1), else_=0)).label("poor"),
        func.sum(case((latest_only.c.total_suitability_score < 20, 1), else_=0)).label("very_poor"),
    ).select_from(latest_only).first()

    land_type_stats = (
        db.query(
            Site.land_type,
            func.avg(latest_only.c.total_suitability_score).label("avg_score"),
            func.count(Site.site_id).label("count"),
        )
        .join(latest_only, Site.site_id == latest_only.c.site_id)
        .group_by(Site.land_type)
        .order_by(desc("avg_score"))
        .limit(5)
        .all()
    )

    resp = StatisticsResponse(
        total_sites=total_sites,
        avg_total_score=round(float(stats.avg_total), 2) if stats.avg_total is not None else None,
        min_total_score=round(float(stats.min_total), 2) if stats.min_total is not None else None,
        max_total_score=round(float(stats.max_total), 2) if stats.max_total is not None else None,
        std_dev_score=std_dev_val,
        avg_solar_score=round(float(stats.avg_solar), 2) if stats.avg_solar is not None else None,
        avg_area_score=round(float(stats.avg_area), 2) if stats.avg_area is not None else None,
        avg_grid_score=round(float(stats.avg_grid), 2) if stats.avg_grid is not None else None,
        avg_slope_score=round(float(stats.avg_slope), 2) if stats.avg_slope is not None else None,
        avg_infra_score=round(float(stats.avg_infra), 2) if stats.avg_infra is not None else None,
        score_distribution=ScoreDistribution(
            excellent=int(dist.excellent or 0),
            good=int(dist.good or 0),
            fair=int(dist.fair or 0),
            poor=int(dist.poor or 0),
            very_poor=int(dist.very_poor or 0),
        ),
        top_land_types=[
            {"land_type": row.land_type, "avg_score": round(float(row.avg_score), 2), "count": row.count}
            for row in land_type_stats
        ],
        last_analysis=stats.last_analysis,
    )
    api_cache.set("statistics", resp)
    return resp
