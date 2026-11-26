"""
Shared SQLAlchemy Query Helpers
-------------------------------
Centralizes the window-function subquery used to fetch each site's latest
analysis result (tie-broken by result_id for sub-second recalculations).
"""
from typing import Optional
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from ..models.site import AnalysisResult


def get_score_category(score: Optional[float]) -> Optional[str]:
    """Map a 0–100 suitability score to its qualitative assessment band."""
    if score is None:
        return None
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Good"
    if score >= 40:
        return "Fair"
    if score >= 20:
        return "Poor"
    return "Very Poor"


def get_latest_result_subquery(db: Session):
    """
    Build a subquery selecting only the newest AnalysisResult per site.

    Orders by both analysis_timestamp and result_id descending so consecutive
    POST /api/analyze calls within the same second remain deterministic.
    """
    return (
        db.query(
            AnalysisResult.site_id,
            AnalysisResult.solar_irradiance_score,
            AnalysisResult.area_score,
            AnalysisResult.grid_distance_score,
            AnalysisResult.slope_score,
            AnalysisResult.infrastructure_score,
            AnalysisResult.total_suitability_score,
            AnalysisResult.analysis_timestamp,
            AnalysisResult.parameters_snapshot,
            func.row_number()
            .over(
                partition_by=AnalysisResult.site_id,
                order_by=(
                    desc(AnalysisResult.analysis_timestamp),
                    desc(AnalysisResult.result_id),
                ),
            )
            .label("rn"),
        )
        .subquery()
    )
