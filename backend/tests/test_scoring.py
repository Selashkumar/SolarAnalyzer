"""
Unit Tests for the Suitability Scoring Engine

Run with:
    pytest tests/ -v
    pytest tests/ -v --tb=short
"""
import pytest
from app.services.scoring import SuitabilityCalculator, ScoreWeights, SiteScores


class TestSolarScore:
    """Tests for solar irradiance scoring."""

    def setup_method(self):
        self.calc = SuitabilityCalculator()

    def test_excellent_irradiance(self):
        """Score should be 100 for >= 5.5 kWh/m²/day."""
        assert self.calc._solar_score(5.5) == 100.0
        assert self.calc._solar_score(6.0) == 100.0
        assert self.calc._solar_score(6.2) == 100.0

    def test_unsuitable_irradiance(self):
        """Score should be 0 for < 3.0 kWh/m²/day."""
        assert self.calc._solar_score(2.9) == 0.0
        assert self.calc._solar_score(0.0) == 0.0
        assert self.calc._solar_score(1.5) == 0.0

    def test_interpolated_irradiance(self):
        """Test linear interpolation between 3.0 and 5.5."""
        assert self.calc._solar_score(3.0) == pytest.approx(0.0, abs=0.01)
        assert self.calc._solar_score(4.25) == pytest.approx(50.0, abs=0.01)
        assert self.calc._solar_score(5.0) == pytest.approx(80.0, abs=0.01)
        assert self.calc._solar_score(4.5) == pytest.approx(60.0, abs=0.01)


class TestAreaScore:
    """Tests for land area scoring."""

    def setup_method(self):
        self.calc = SuitabilityCalculator()

    def test_large_area(self):
        """Score should be 100 for >= 50,000 m²."""
        assert self.calc._area_score(50000) == 100.0
        assert self.calc._area_score(95000) == 100.0

    def test_small_area(self):
        """Score should be 0 for < 5,000 m²."""
        assert self.calc._area_score(4999) == 0.0
        assert self.calc._area_score(0) == 0.0

    def test_interpolated_area(self):
        """Test linear interpolation."""
        assert self.calc._area_score(27500) == pytest.approx(50.0, abs=0.1)
        assert self.calc._area_score(25000) == pytest.approx(44.44, abs=0.1)


class TestGridScore:
    """Tests for power grid distance scoring (inverse)."""

    def setup_method(self):
        self.calc = SuitabilityCalculator()

    def test_adjacent_to_grid(self):
        """Score should be 100 for <= 1 km."""
        assert self.calc._grid_score(0.5) == 100.0
        assert self.calc._grid_score(1.0) == 100.0

    def test_remote_from_grid(self):
        """Score should be 0 for >= 20 km."""
        assert self.calc._grid_score(20.0) == 0.0
        assert self.calc._grid_score(25.0) == 0.0

    def test_interpolated_grid(self):
        """Test inverse linear relationship."""
        # At 10.5 km: 100 - ((10.5-1)/19)*100 = 100 - 50 = 50
        assert self.calc._grid_score(10.5) == pytest.approx(50.0, abs=0.1)


class TestSlopeScore:
    """Tests for terrain slope scoring (tiered)."""

    def setup_method(self):
        self.calc = SuitabilityCalculator()

    def test_flat_terrain(self):
        """Score should be 100 for <= 5 degrees."""
        assert self.calc._slope_score(0.0) == 100.0
        assert self.calc._slope_score(2.5) == 100.0
        assert self.calc._slope_score(5.0) == 100.0

    def test_steep_terrain(self):
        """Score should be 0 for > 20 degrees."""
        assert self.calc._slope_score(20.1) == 0.0
        assert self.calc._slope_score(25.0) == 0.0

    def test_tier1_slope(self):
        """5-15 degrees: score from 100 to 50."""
        assert self.calc._slope_score(10.0) == pytest.approx(75.0, abs=0.1)
        assert self.calc._slope_score(15.0) == pytest.approx(50.0, abs=0.1)

    def test_tier2_slope(self):
        """15-20 degrees: score from 50 to 0."""
        assert self.calc._slope_score(17.5) == pytest.approx(25.0, abs=0.1)
        assert self.calc._slope_score(18.0) == pytest.approx(20.0, abs=0.1)


class TestInfraScore:
    """Tests for road/infrastructure proximity scoring."""

    def setup_method(self):
        self.calc = SuitabilityCalculator()

    def test_adjacent_to_road(self):
        """Score should be 100 for <= 0.5 km."""
        assert self.calc._infra_score(0.2) == 100.0
        assert self.calc._infra_score(0.5) == 100.0

    def test_remote_from_road(self):
        """Score should be 0 for >= 5 km."""
        assert self.calc._infra_score(5.0) == 0.0
        assert self.calc._infra_score(6.0) == 0.0

    def test_interpolated_infra(self):
        """Test inverse linear interpolation."""
        # At 2.75 km: 100 - ((2.75 - 0.5) / 4.5) * 100 = 50
        assert self.calc._infra_score(2.75) == pytest.approx(50.0, abs=0.1)


class TestWeightedTotal:
    """Tests for the complete scoring calculation."""

    def test_perfect_site(self):
        """Site 9 (Sulur Airbase) should score very high."""
        calc = SuitabilityCalculator()
        scores = calc.calculate(
            solar_irradiance_kwh=6.2,  # → 100
            area_sqm=95000,            # → 100
            grid_distance_km=0.5,      # → 100
            slope_degrees=0.8,         # → 100
            road_distance_km=0.2,      # → 100
        )
        assert scores.total_suitability_score == pytest.approx(100.0, abs=0.01)

    def test_poor_site(self):
        """Hilly, remote site should score low."""
        calc = SuitabilityCalculator()
        scores = calc.calculate(
            solar_irradiance_kwh=4.2,  # Poor solar
            area_sqm=15000,            # Small area
            grid_distance_km=12.5,     # Far from grid
            slope_degrees=15.8,        # Steep slope
            road_distance_km=4.2,      # Far from roads
        )
        assert scores.total_suitability_score < 50.0

    def test_custom_weights(self):
        """Custom weights should change relative scoring."""
        solar_priority = ScoreWeights(solar=0.80, area=0.05, grid=0.05, slope=0.05, infrastructure=0.05)
        calc = SuitabilityCalculator(weights=solar_priority)
        scores = calc.calculate(
            solar_irradiance_kwh=5.5,  # → 100 solar score
            area_sqm=5000,             # → low area score
            grid_distance_km=19,       # → low grid score
            slope_degrees=18,          # → low slope score
            road_distance_km=4.9,      # → low infra score
        )
        # With 80% weight on solar, total should be dominated by solar
        assert scores.total_suitability_score > 70.0

    def test_weights_must_sum_to_one(self):
        """Invalid weights should raise ValueError."""
        with pytest.raises(ValueError, match="sum to 1.0"):
            invalid_weights = ScoreWeights(solar=0.5, area=0.5, grid=0.5, slope=0.1, infrastructure=0.1)
            invalid_weights.validate()

    def test_score_category_excellent(self):
        """Sites with score >= 80 should be categorized as Excellent."""
        scores = SiteScores(total_suitability_score=85.0)
        assert scores.category == "Excellent"

    def test_score_category_very_poor(self):
        """Sites with score < 20 should be categorized as Very Poor."""
        scores = SiteScores(total_suitability_score=15.0)
        assert scores.category == "Very Poor"

    def test_zero_area_and_extreme_values(self):
        """Zero area and extreme measurements should remain bounded in [0, 100]."""
        calc = SuitabilityCalculator()
        scores = calc.calculate(
            solar_irradiance_kwh=10.0,
            area_sqm=0,
            grid_distance_km=500.0,
            slope_degrees=45.0,
            road_distance_km=100.0,
        )
        assert 0.0 <= scores.total_suitability_score <= 100.0
        assert scores.area_score == 0.0
        assert scores.grid_distance_score == 0.0
        assert scores.slope_score == 0.0
        assert scores.infrastructure_score == 0.0

    def test_negative_measurement_raises_value_error(self):
        """Negative physical measurements must be rejected."""
        calc = SuitabilityCalculator()
        with pytest.raises(ValueError, match="cannot be negative"):
            calc.calculate(5.0, 20000, -1.0, 2.0, 1.0)

    def test_missing_or_nan_measurement_raises_value_error(self):
        """None or NaN measurements must be rejected."""
        calc = SuitabilityCalculator()
        with pytest.raises(ValueError, match="Invalid measurement"):
            calc.calculate(None, 20000, 1.0, 2.0, 1.0)
        with pytest.raises(ValueError, match="Invalid measurement"):
            calc.calculate(float("nan"), 20000, 1.0, 2.0, 1.0)
