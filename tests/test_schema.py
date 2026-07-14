"""Tests for PipelineConfig validation."""

import pytest
from pydantic import ValidationError

from config.schema import PipelineConfig


class TestDefaults:
    """Default values match the spec."""

    def test_all_defaults(self):
        cfg = PipelineConfig()
        assert cfg.seed is None
        assert cfg.min_drivable_width_m == 1.5
        assert cfg.track_length_m == "uniform(60, 90)"
        assert cfg.wall_thickness_m == "norm(loc=0.25, scale=0.025)"
        assert cfg.friction_mu == "norm(loc=0.9, scale=0.05)"
        assert cfg.safety_margin_m == "uniform(0.8, 1.0)"
        assert cfg.v_max_mps == 15.0
        assert cfg.export_occupancy_grid is True
        assert cfg.export_usd is False


class TestDistributionValidation:
    """Valid and invalid distribution strings."""

    @pytest.mark.parametrize("field,value", [
        ("track_length_m", "uniform(70, 100)"),
        ("wall_thickness_m", "norm(loc=0.3, scale=0.01)"),
        ("friction_mu", "beta(a=2, b=5)"),
        ("safety_margin_m", "uniform(0.5, 1.5)"),
    ])
    def test_valid_distributions(self, field, value):
        cfg = PipelineConfig(**{field: value})
        assert getattr(cfg, field) == value

    def test_distribution_with_bound_keywords(self):
        cfg = PipelineConfig(track_length_m="uniform(0, 100, min=20, max=80)")
        assert "min=20" in cfg.track_length_m
        assert "max=80" in cfg.track_length_m

    @pytest.mark.parametrize("field,value", [
        ("track_length_m", "uniform(bad)"),
        ("wall_thickness_m", "norm(loc=bad)"),
        ("friction_mu", "bogus(1, 2)"),
        ("safety_margin_m", "norm(loc=0, scale=)"),
    ])
    def test_invalid_distributions(self, field, value):
        with pytest.raises(ValidationError, match="Invalid distribution"):
            PipelineConfig(**{field: value})

    def test_plain_string_without_parens_passes(self):
        """Strings without '(' are not treated as distributions."""
        cfg = PipelineConfig(track_length_m="hello")
        assert cfg.track_length_m == "hello"


class TestDeterministicOverrides:
    """Float/int values on distribution fields pass through."""

    def test_float_override(self):
        cfg = PipelineConfig(track_length_m=75.5)
        assert cfg.track_length_m == 75.5

    def test_int_coerced_to_float(self):
        cfg = PipelineConfig(track_length_m=80)
        assert cfg.track_length_m == 80.0
        assert isinstance(cfg.track_length_m, float)


class TestPositiveConstraints:
    """Physical dimensions must be > 0."""

    @pytest.mark.parametrize("field,value", [
        ("min_drivable_width_m", 0.0),
        ("min_drivable_width_m", -1.0),
        ("v_max_mps", 0.0),
        ("v_max_mps", -5.0),
    ])
    def test_non_positive_rejected(self, field, value):
        with pytest.raises(ValidationError, match="Must be > 0"):
            PipelineConfig(**{field: value})


class TestExtraFields:
    """Unknown keys are forbidden."""

    def test_extra_field_rejected(self):
        with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
            PipelineConfig(nonexistent=42)

    def test_typo_in_field_name_rejected(self):
        """A typo like track_length_mm should not silently default."""
        with pytest.raises(ValidationError):
            PipelineConfig(track_length_mm="uniform(70, 100)")


class TestPrivateAttr:
    """_dist_expressions is initialized but excluded from dump."""

    def test_default_factory_creates_empty_dict(self):
        cfg = PipelineConfig()
        assert cfg._dist_expressions == {}

    def test_not_in_model_dump(self):
        cfg = PipelineConfig()
        assert "_dist_expressions" not in cfg.model_dump()
