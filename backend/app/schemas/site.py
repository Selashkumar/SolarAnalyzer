"""
Pydantic schemas for request/response validation and serialization.
"""
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Optional
from datetime import datetime


# ─────────────────────────── Score Breakdown ───────────────────────────────

class ScoreBreakdown(BaseModel):
    """Individual component scores used to compute the total suitability score."""
    solar_irradiance_score: float = Field(..., ge=0, le=100, description="Solar irradiance component score")
    area_score: float = Field(..., ge=0, le=100, description="Available land area component score")
    grid_distance_score: float = Field(..., ge=0, le=100, description="Grid proximity component score")
    slope_score: float = Field(..., ge=0, le=100, description="Terrain slope component score")
    infrastructure_score: float = Field(..., ge=0, le=100, description="Road proximity component score")

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────── Site Schemas ──────────────────────────────────

class SiteBase(BaseModel):
    """Shared fields for Site read operations."""
    site_id: int
    site_name: str
    latitude: float
    longitude: float
    area_sqm: int
    solar_irradiance_kwh: float
    grid_distance_km: float
    slope_degrees: float
    road_distance_km: float
    elevation_m: int
    land_type: str
    region: str

    model_config = ConfigDict(from_attributes=True)


class SiteListItem(SiteBase):
    """Lightweight site response for list views (map markers, tables)."""
    total_suitability_score: Optional[float] = None
    score_category: Optional[str] = None
    analysis_timestamp: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SiteDetail(SiteBase):
    """Full site response including complete score breakdown."""
    score_breakdown: Optional[ScoreBreakdown] = None
    total_suitability_score: Optional[float] = None
    score_category: Optional[str] = None
    analysis_timestamp: Optional[datetime] = None
    parameters_snapshot: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────── Analysis Schemas ──────────────────────────────

class AnalysisWeights(BaseModel):
    """
    Custom weight configuration for suitability recalculation.
    All weights must be between 0-1 and must sum to exactly 1.0.
    """
    solar: float = Field(0.35, ge=0, le=1, description="Weight for solar irradiance (default: 0.35)")
    area: float = Field(0.25, ge=0, le=1, description="Weight for land area (default: 0.25)")
    grid: float = Field(0.20, ge=0, le=1, description="Weight for grid distance (default: 0.20)")
    slope: float = Field(0.15, ge=0, le=1, description="Weight for terrain slope (default: 0.15)")
    infrastructure: float = Field(0.05, ge=0, le=1, description="Weight for road proximity (default: 0.05)")

    @model_validator(mode="after")
    def weights_must_sum_to_one(self):
        """Validate that all weights sum to 1.0 (tolerance: ±0.001)."""
        total = self.solar + self.area + self.grid + self.slope + self.infrastructure
        if abs(total - 1.0) > 0.001:
            raise ValueError(
                f"All weights must sum to 1.0, but got {total:.4f}. "
                f"Adjust values: solar={self.solar}, area={self.area}, "
                f"grid={self.grid}, slope={self.slope}, infrastructure={self.infrastructure}"
            )
        return self


class AnalyzeRequest(BaseModel):
    """Request body for POST /api/analyze — custom weight recalculation."""
    weights: AnalysisWeights = Field(
        default_factory=AnalysisWeights,
        description="Custom scoring weights (must sum to 1.0)"
    )


class AnalyzeResponse(BaseModel):
    """Response after recalculating scores with custom weights."""
    message: str
    sites_updated: int
    weights_used: AnalysisWeights
    top_site: Optional[SiteListItem] = None


# ─────────────────────────── Statistics Schema ─────────────────────────────

class ScoreDistribution(BaseModel):
    """Score distribution across categories."""
    excellent: int = Field(..., description="Sites scoring 80-100")
    good: int = Field(..., description="Sites scoring 60-79")
    fair: int = Field(..., description="Sites scoring 40-59")
    poor: int = Field(..., description="Sites scoring 20-39")
    very_poor: int = Field(..., description="Sites scoring 0-19")


class StatisticsResponse(BaseModel):
    """Summary statistics across all analyzed sites."""
    total_sites: int
    avg_total_score: Optional[float] = None
    min_total_score: Optional[float] = None
    max_total_score: Optional[float] = None
    std_dev_score: Optional[float] = None
    avg_solar_score: Optional[float] = None
    avg_area_score: Optional[float] = None
    avg_grid_score: Optional[float] = None
    avg_slope_score: Optional[float] = None
    avg_infra_score: Optional[float] = None
    score_distribution: Optional[ScoreDistribution] = None
    top_land_types: Optional[list] = None
    last_analysis: Optional[datetime] = None


# ─────────────────────────── Pagination Schema ─────────────────────────────

class PaginatedSites(BaseModel):
    """Paginated list of sites."""
    total: int
    limit: int
    offset: int
    items: list[SiteListItem]


class UploadResponse(BaseModel):
    """Summary response for POST /api/sites/upload."""
    message: str
    inserted: int
    skipped_duplicates: int
    invalid_rows: int
    errors: list[str] = []
