"""
SQLAlchemy ORM models for the Solar Site Analyzer database.
"""
from sqlalchemy import (
    Column, Integer, String, DECIMAL, TIMESTAMP, Boolean, Text, JSON,
    ForeignKey, func, Index
)
from sqlalchemy.orm import relationship
from ..database import Base


class Site(Base):
    """
    Represents a potential solar panel installation site with spatial data.
    Maps to the 'sites' table in the database.
    """
    __tablename__ = "sites"

    site_id = Column(Integer, primary_key=True, autoincrement=True)
    site_name = Column(String(255), nullable=False)
    latitude = Column(DECIMAL(10, 7), nullable=False)
    longitude = Column(DECIMAL(10, 7), nullable=False)
    area_sqm = Column(Integer, nullable=False)
    solar_irradiance_kwh = Column(DECIMAL(4, 2), nullable=False, comment="kWh/m²/day")
    grid_distance_km = Column(DECIMAL(5, 2), nullable=False, comment="Distance to nearest power grid (km)")
    slope_degrees = Column(DECIMAL(4, 2), nullable=False, comment="Terrain slope in degrees")
    road_distance_km = Column(DECIMAL(5, 2), nullable=False, comment="Distance to nearest road (km)")
    elevation_m = Column(Integer, nullable=False, comment="Elevation above sea level (m)")
    land_type = Column(String(50), nullable=False)
    region = Column(String(100), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Relationship to analysis results
    analysis_results = relationship(
        "AnalysisResult", back_populates="site",
        cascade="all, delete-orphan",
        order_by="AnalysisResult.analysis_timestamp.desc()"
    )

    __table_args__ = (
        Index("idx_latitude", "latitude"),
        Index("idx_longitude", "longitude"),
        Index("idx_region", "region"),
        Index("idx_land_type", "land_type"),
    )

    def __repr__(self):
        return f"<Site id={self.site_id} name='{self.site_name}'>"


class AnalysisParameter(Base):
    """
    Configurable weight parameters for the suitability scoring formula.
    Maps to the 'analysis_parameters' table.
    """
    __tablename__ = "analysis_parameters"

    param_id = Column(Integer, primary_key=True, autoincrement=True)
    parameter_name = Column(String(100), nullable=False, unique=True)
    weight_value = Column(DECIMAL(4, 3), nullable=False, comment="Weight between 0 and 1")
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<AnalysisParameter name='{self.parameter_name}' weight={self.weight_value}>"


class AnalysisResult(Base):
    """
    Stores the calculated suitability scores for each site.
    Maps to the 'analysis_results' table.
    Keeps a history of recalculations with different weight snapshots.
    """
    __tablename__ = "analysis_results"

    result_id = Column(Integer, primary_key=True, autoincrement=True)
    site_id = Column(Integer, ForeignKey("sites.site_id", ondelete="CASCADE"), nullable=False)
    solar_irradiance_score = Column(DECIMAL(5, 2), nullable=False)
    area_score = Column(DECIMAL(5, 2), nullable=False)
    grid_distance_score = Column(DECIMAL(5, 2), nullable=False)
    slope_score = Column(DECIMAL(5, 2), nullable=False)
    infrastructure_score = Column(DECIMAL(5, 2), nullable=False)
    total_suitability_score = Column(DECIMAL(5, 2), nullable=False, comment="Final weighted score 0-100")
    analysis_timestamp = Column(TIMESTAMP, server_default=func.now())
    parameters_snapshot = Column(JSON, comment="Weights used for this analysis run")

    # Relationship back to parent site
    site = relationship("Site", back_populates="analysis_results")

    __table_args__ = (
        Index("idx_total_score", "total_suitability_score"),
        Index("idx_site_id_ar", "site_id"),
        Index("idx_analysis_timestamp", "analysis_timestamp"),
    )

    def __repr__(self):
        return f"<AnalysisResult site_id={self.site_id} score={self.total_suitability_score}>"
