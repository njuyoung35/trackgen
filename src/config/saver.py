"""Configuration saver — export to YAML and overwrite project defaults."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from config.schema import PipelineConfig

# YAML template sections with comments.
_YAML_TEMPLATE = """\
# Project defaults for track generation pipeline
# All probabilistic parameters use distparser syntax (function-call strings)

# Deterministic settings
seed: {seed}
min_drivable_width_m: {min_drivable_width_m}

# Probabilistic parameters (as strings)
track_length_m: {track_length_m}
wall_thickness_m: {wall_thickness_m}

# Optimizer settings (mapped to f110.ini)
friction_mu: {friction_mu}
safety_margin_m: {safety_margin_m}
v_max_mps: {v_max_mps}

# Export options
export_occupancy_grid: {export_occupancy_grid}
export_usd: {export_usd}
"""


def _yaml_value(value: Any) -> str:
    """Format a single value for YAML output.

    Distribution strings are quoted; ``None`` becomes ``null``;
    booleans become ``true``/``false``; numbers are unquoted.
    """
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        # Distribution expressions need double-quoting for YAML safety.
        return f'"{value}"'
    return str(value)


def _build_yaml(config: PipelineConfig) -> str:
    """Build a YAML string from *config*, preserving distribution strings."""
    data = config.model_dump()
    dist_exprs = config._dist_expressions

    values: dict[str, str] = {}
    for field in PipelineConfig.model_fields:
        if field in dist_exprs:
            # Use the original expression if available, else the resolved value.
            expr = dist_exprs[field]
            values[field] = _yaml_value(expr if expr is not None else data[field])
        elif field in data:
            values[field] = _yaml_value(data[field])

    return _YAML_TEMPLATE.format(**values)


def export_config(config: PipelineConfig, path: str | Path) -> Path:
    """Write *config* to *path* as YAML, preserving original distribution strings.

    Distribution-capable fields are written as their original expression
    strings (from ``_dist_expressions``), not the resolved floats.
    Deterministic overrides are written as plain numbers.

    Returns the resolved ``Path`` written to.
    """
    path = Path(path)
    yaml_text = _build_yaml(config)
    path.write_text(yaml_text)
    return path


def make_default(config: PipelineConfig) -> Path:
    """Overwrite ``config/pipeline/default.yaml`` with *config*.

    If an existing default file is present it is renamed to
    ``default.yaml.bak`` before writing.  Returns the path to the
    new default file.
    """
    default_path = Path("config/pipeline/default.yaml")
    if default_path.is_file():
        backup_path = default_path.with_suffix(".yaml.bak")
        default_path.rename(backup_path)
    return export_config(config, default_path)
