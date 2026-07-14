"""Tests for configuration loader priority and distribution resolution."""

import pytest

from config import PipelineConfig, load_config


class TestDefaultLoad:
    """Loading with no arguments uses project defaults."""

    def test_returns_pipeline_config(self):
        cfg = load_config()
        assert isinstance(cfg, PipelineConfig)

    def test_distributions_are_resolved_to_floats(self):
        cfg = load_config()
        assert isinstance(cfg.track_length_m, float)
        assert isinstance(cfg.wall_thickness_m, float)
        assert isinstance(cfg.friction_mu, float)
        assert isinstance(cfg.safety_margin_m, float)


class TestSeedReproducibility:
    """Same seed → same resolved values."""

    def test_same_seed_gives_same_result(self):
        a = load_config(cli_args={"seed": 42})
        b = load_config(cli_args={"seed": 42})
        assert a.track_length_m == b.track_length_m
        assert a.wall_thickness_m == b.wall_thickness_m
        assert a.friction_mu == b.friction_mu
        assert a.safety_margin_m == b.safety_margin_m

    def test_different_seeds_give_different_results(self):
        a = load_config(cli_args={"seed": 1})
        b = load_config(cli_args={"seed": 999})
        # Extremely unlikely all four distributions produce identical values.
        diffs = [
            a.track_length_m != b.track_length_m,
            a.wall_thickness_m != b.wall_thickness_m,
            a.friction_mu != b.friction_mu,
            a.safety_margin_m != b.safety_margin_m,
        ]
        assert any(diffs), "Expected at least one field to differ with different seeds"


class TestPriorityChain:
    """Defaults < config_file < cli_args."""

    def test_cli_overrides_default(self):
        cfg = load_config(cli_args={"v_max_mps": 25.0})
        assert cfg.v_max_mps == 25.0

    def test_cli_overrides_dist_field_with_float(self):
        cfg = load_config(cli_args={"track_length_m": 80.0})
        assert cfg.track_length_m == 80.0

    def test_cli_overrides_dist_field_with_dist_string(self):
        cfg = load_config(
            cli_args={"seed": 42, "track_length_m": "uniform(70, 100)"}
        )
        ref = load_config(cli_args={"seed": 42})
        # Different distribution → different resolved value.
        assert cfg.track_length_m != ref.track_length_m

    def test_config_file_loaded(self, tmp_path):
        """A config file merges over defaults."""
        import yaml

        file_path = tmp_path / "test.yaml"
        file_path.write_text(yaml.dump({"seed": 99, "v_max_mps": 30.0}))

        cfg = load_config(config_file=str(file_path))
        assert cfg.seed == 99
        assert cfg.v_max_mps == 30.0

    def test_cli_overrides_file(self, tmp_path):
        """cli_args beats config_file."""
        import yaml

        file_path = tmp_path / "test.yaml"
        file_path.write_text(yaml.dump({"seed": 1, "v_max_mps": 10.0}))

        cfg = load_config(config_file=str(file_path), cli_args={"v_max_mps": 50.0})
        assert cfg.v_max_mps == 50.0  # CLI wins
        assert cfg.seed == 1          # file value preserved

    def test_missing_config_file_raises(self):
        with pytest.raises(FileNotFoundError, match="Config file not found"):
            load_config(config_file="nonexistent.yaml")


class TestBoundClamping:
    """Bound keywords in distribution strings are enforced."""

    def test_min_clamp(self):
        cfg = load_config(
            cli_args={"seed": 42, "track_length_m": "uniform(0, 100, min=50, max=50)"}
        )
        assert cfg.track_length_m == 50.0

    def test_max_clamp(self):
        cfg = load_config(
            cli_args={"seed": 42, "friction_mu": "uniform(0, 10, min=8, max=8)"}
        )
        assert cfg.friction_mu == 8.0


class TestDistExpressions:
    """_dist_expressions is populated correctly."""

    def test_distribution_strings_recorded(self):
        cfg = load_config(cli_args={"track_length_m": "uniform(70, 100)"})
        assert cfg._dist_expressions["track_length_m"] == "uniform(70, 100)"

    def test_deterministic_override_is_none(self):
        cfg = load_config(cli_args={"track_length_m": 75.0})
        assert cfg._dist_expressions["track_length_m"] is None
