"""
Suitability Scoring Engine
--------------------------
Implements the solar site suitability scoring algorithm as defined in the
Scoring_Calculation_Reference.md document.

Formula:
    Total = (solar × 0.35) + (area × 0.25) + (grid × 0.20) + (slope × 0.15) + (infra × 0.05)

Each component is normalized to a 0-100 scale before weighting.
"""
from dataclasses import dataclass
from typing import Optional
import math


@dataclass
class ScoreWeights:
    """
    Weight configuration for the scoring formula.
    Default weights as specified in the assessment requirements.
    """
    solar: float = 0.35
    area: float = 0.25
    grid: float = 0.20
    slope: float = 0.15
    infrastructure: float = 0.05

    def validate(self) -> bool:
        """Ensure all weights are in [0,1] and sum to 1.0."""
        weights = [self.solar, self.area, self.grid, self.slope, self.infrastructure]
        if any(w < 0 or w > 1 for w in weights):
            raise ValueError("Each weight must be between 0 and 1.")
        total = sum(weights)
        if abs(total - 1.0) > 0.001:
            raise ValueError(f"Weights must sum to 1.0, got {total:.4f}.")
        return True

    def to_snapshot(self) -> dict[str, float]:
        """Serialize weights using the DB JSON snapshot schema keys."""
        return {
            "solar_weight": self.solar,
            "area_weight": self.area,
            "grid_weight": self.grid,
            "slope_weight": self.slope,
            "infra_weight": self.infrastructure,
        }


@dataclass
class SiteScores:
    """Container for all computed component and total scores."""
    solar_irradiance_score: float = 0.0
    area_score: float = 0.0
    grid_distance_score: float = 0.0
    slope_score: float = 0.0
    infrastructure_score: float = 0.0
    total_suitability_score: float = 0.0

    @property
    def category(self) -> str:
        """Return human-readable category based on total score."""
        score = self.total_suitability_score
        if score >= 80:
            return "Excellent"
        elif score >= 60:
            return "Good"
        elif score >= 40:
            return "Fair"
        elif score >= 20:
            return "Poor"
        else:
            return "Very Poor"

    def to_dict(self) -> dict:
        return {
            "solar_irradiance_score": self.solar_irradiance_score,
            "area_score": self.area_score,
            "grid_distance_score": self.grid_distance_score,
            "slope_score": self.slope_score,
            "infrastructure_score": self.infrastructure_score,
            "total_suitability_score": self.total_suitability_score,
            "category": self.category,
        }


class SuitabilityCalculator:
    """
    Calculates solar site suitability scores using spatial analysis.

    Each factor is independently normalized to [0, 100] before the
    weighted sum is computed. This allows users to adjust relative
    importance without breaking individual scoring bounds.

    Usage:
        calc = SuitabilityCalculator()
        scores = calc.calculate(
            solar_irradiance_kwh=5.8,
            area_sqm=45000,
            grid_distance_km=2.5,
            slope_degrees=3.2,
            road_distance_km=0.8
        )
        print(scores.total_suitability_score)  # e.g., 76.42
    """

    def __init__(self, weights: Optional[ScoreWeights] = None):
        self.weights = weights or ScoreWeights()
        self.weights.validate()

    # ───────────────────────── Individual Scorers ─────────────────────────

    @staticmethod
    def _solar_score(solar_irradiance_kwh: float) -> float:
        """
        Score based on average daily solar irradiance.
        - >= 5.5 kWh/m²/day → 100 (excellent)
        - < 3.0 kWh/m²/day  → 0   (unsuitable)
        - Linear interpolation between 3.0 and 5.5
        """
        if solar_irradiance_kwh >= 5.5:
            return 100.0
        elif solar_irradiance_kwh < 3.0:
            return 0.0
        else:
            return ((solar_irradiance_kwh - 3.0) / 2.5) * 100

    @staticmethod
    def _area_score(area_sqm: float) -> float:
        """
        Score based on available land area.
        - >= 50,000 m² → 100 (can support 5+ MW)
        - < 5,000 m²   → 0   (too small)
        - Linear interpolation between 5,000 and 50,000
        """
        if area_sqm >= 50000:
            return 100.0
        elif area_sqm < 5000:
            return 0.0
        else:
            return ((area_sqm - 5000) / 45000) * 100

    @staticmethod
    def _grid_score(grid_distance_km: float) -> float:
        """
        Score based on distance to nearest power grid (inverse relationship).
        Closer to grid = higher score (lower connection cost).
        - <= 1 km  → 100 (excellent, low cost)
        - >= 20 km → 0   (prohibitive)
        - Linear decrease between 1 and 20 km
        """
        if grid_distance_km <= 1.0:
            return 100.0
        elif grid_distance_km >= 20.0:
            return 0.0
        else:
            return 100 - ((grid_distance_km - 1.0) / 19.0) * 100

    @staticmethod
    def _slope_score(slope_degrees: float) -> float:
        """
        Score based on terrain slope (flatter is better for panel installation).
        - 0-5°:   100  (minimal installation difficulty)
        - 5-15°:  Linear decline from 100 to 50
        - 15-20°: Linear decline from 50 to 0
        - > 20°:  0    (impractical)
        """
        if slope_degrees <= 5.0:
            return 100.0
        elif slope_degrees > 20.0:
            return 0.0
        elif slope_degrees <= 15.0:
            # Tier 1: 5–15 degrees, scores 100→50
            return 100.0 - ((slope_degrees - 5.0) / 10.0) * 50.0
        else:
            # Tier 2: 15–20 degrees, scores 50→0
            return 50.0 - ((slope_degrees - 15.0) / 5.0) * 50.0

    @staticmethod
    def _infra_score(road_distance_km: float) -> float:
        """
        Score based on distance to nearest road/infrastructure (inverse).
        - <= 0.5 km → 100 (direct access, standard construction cost)
        - >= 5 km   → 0   (prohibitive access road requirement)
        - Linear decrease between 0.5 and 5 km
        """
        if road_distance_km <= 0.5:
            return 100.0
        elif road_distance_km >= 5.0:
            return 0.0
        else:
            return 100.0 - ((road_distance_km - 0.5) / 4.5) * 100.0

    # ───────────────────────── Main Calculator ────────────────────────────

    def calculate(
        self,
        solar_irradiance_kwh: float,
        area_sqm: float,
        grid_distance_km: float,
        slope_degrees: float,
        road_distance_km: float,
    ) -> SiteScores:
        """
        Calculate all individual scores and the weighted total.

        Validates that all measurements are finite, non-null, and non-negative
        before normalizing each factor to [0, 100].

        Returns:
            SiteScores: Dataclass with all component scores, total, and category.
        """
        measurements = {
            "solar_irradiance_kwh": solar_irradiance_kwh,
            "area_sqm": area_sqm,
            "grid_distance_km": grid_distance_km,
            "slope_degrees": slope_degrees,
            "road_distance_km": road_distance_km,
        }
        for name, val in measurements.items():
            if val is None or not isinstance(val, (int, float)) or math.isnan(val) or math.isinf(val):
                raise ValueError(f"Invalid measurement for {name}: {val!r}")
            if val < 0:
                raise ValueError(f"Measurement {name} cannot be negative: {val}")

        solar = self._solar_score(float(solar_irradiance_kwh))
        area = self._area_score(float(area_sqm))
        grid = self._grid_score(float(grid_distance_km))
        slope = self._slope_score(float(slope_degrees))
        infra = self._infra_score(float(road_distance_km))

        total = (
            solar * self.weights.solar
            + area * self.weights.area
            + grid * self.weights.grid
            + slope * self.weights.slope
            + infra * self.weights.infrastructure
        )

        return SiteScores(
            solar_irradiance_score=round(solar, 2),
            area_score=round(area, 2),
            grid_distance_score=round(grid, 2),
            slope_score=round(slope, 2),
            infrastructure_score=round(infra, 2),
            total_suitability_score=round(total, 2),
        )
