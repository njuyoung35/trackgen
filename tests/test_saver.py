"""Tests for configuration saver — export and make-default."""

import yaml

from config import export_config, load_config, make_default


class TestExportConfig:
    """export_config writes valid YAML with distribution strings preserved."""

    def test_distribution_string_preserved(self, tmp_path):
        cfg = load_config(cli_args={"seed": 42, "track_length_m": "uniform(70, 100)"})
        path = tmp_path / "export.yaml"
        export_config(cfg, path)

        text = path.read_text()
        assert '"uniform(70, 100)"' in text

    def test_deterministic_override_writes_number(self, tmp_path):
        cfg = load_config(cli_args={"track_length_m": 75.0})
        path = tmp_path / "export.yaml"
        export_config(cfg, path)

        text = path.read_text()
        assert "track_length_m: 75.0" in text
        assert '"75.0"' not in text

    def test_round_trip_seeded(self, tmp_path):
        """Export → load with same seed gives identical resolved values."""
        cfg = load_config(cli_args={"seed": 42, "track_length_m": "uniform(70, 100)"})
        path = tmp_path / "roundtrip.yaml"
        export_config(cfg, path)

        reloaded = load_config(config_file=str(path), cli_args={"seed": 42})
        assert reloaded.track_length_m == cfg.track_length_m
        assert reloaded.wall_thickness_m == cfg.wall_thickness_m

    def test_exported_yaml_is_valid(self, tmp_path):
        """The exported file can be parsed by PyYAML."""
        cfg = load_config(cli_args={"seed": 1})
        path = tmp_path / "export.yaml"
        export_config(cfg, path)

        data = yaml.safe_load(path.read_text())
        assert isinstance(data, dict)
        assert "track_length_m" in data
        assert isinstance(data["track_length_m"], str)

    def test_bool_fields_exported(self, tmp_path):
        cfg = load_config(cli_args={"export_occupancy_grid": False, "export_usd": True})
        path = tmp_path / "export.yaml"
        export_config(cfg, path)

        text = path.read_text()
        assert "export_occupancy_grid: false" in text
        assert "export_usd: true" in text

    def test_null_seed_exported(self, tmp_path):
        cfg = load_config()  # seed is None (random)
        path = tmp_path / "export.yaml"
        export_config(cfg, path)

        text = path.read_text()
        assert "seed: null" in text

    def test_returns_path(self, tmp_path):
        cfg = load_config()
        path = tmp_path / "export.yaml"
        result = export_config(cfg, path)
        assert result == path


class TestMakeDefault:
    """make_default overwrites config/pipeline/default.yaml with backup."""

    def test_creates_backup_and_overwrites(self, tmp_path, monkeypatch):
        """Existing default.yaml → backed up as .bak, then overwritten."""
        pipeline_dir = tmp_path / "config" / "pipeline"
        pipeline_dir.mkdir(parents=True)
        default_file = pipeline_dir / "default.yaml"
        default_file.write_text("# original\nseed: null\n")

        monkeypatch.chdir(tmp_path)

        cfg = load_config(cli_args={"seed": 42})
        make_default(cfg)

        bak = pipeline_dir / "default.yaml.bak"
        assert bak.is_file(), "Backup not created"
        assert "# original" in bak.read_text()

        new_content = default_file.read_text()
        assert "seed: 42" in new_content

    def test_overwrites_default_with_new_values(self, tmp_path, monkeypatch):
        """make_default writes new values to default.yaml; backs up previous."""
        import yaml as _yaml

        pipeline_dir = tmp_path / "config" / "pipeline"
        pipeline_dir.mkdir(parents=True)
        default_file = pipeline_dir / "default.yaml"
        default_file.write_text(_yaml.dump({"seed": 1}))

        monkeypatch.chdir(tmp_path)

        cfg = load_config(cli_args={"seed": 99})
        make_default(cfg)

        bak = default_file.with_suffix(".yaml.bak")
        assert bak.is_file()
        assert "seed: 99" in default_file.read_text()
