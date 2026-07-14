"""Configuration loader with priority chain and distribution resolution."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from distparser import DistGraph

from config.schema import PipelineConfig


def _snapshot_expressions(config: PipelineConfig) -> None:
    """Record original distribution strings before resolution.

    Populates ``config._dist_expressions`` so the saver can write back
    distribution strings instead of resolved floats.
    """
    for field in PipelineConfig.DIST_FIELDS:
        value = getattr(config, field)
        config._dist_expressions[field] = value if isinstance(value, str) else None


def _load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file, returning its contents as a dict.

    Raises:
        FileNotFoundError: If *path* does not exist.
        yaml.YAMLError: If the file contains invalid YAML.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Config file not found: {path}")
    try:
        with path.open() as fh:
            data = yaml.safe_load(fh)
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Invalid YAML in {path}: {e}") from e
    return data or {}


def _resolve_distributions(config: PipelineConfig) -> PipelineConfig:
    """Resolve distribution strings to sampled floats via ``DistGraph``.

    Distribution-capable fields are fed into a ``DistGraph`` keyed by
    field name.  Deterministic floats pass through unchanged.
    Bound keywords (``min=``, ``max=``, etc.) embedded in distribution
    expressions are automatically extracted and enforced by ``DistGraph``.

    Returns a new ``PipelineConfig`` with resolved numeric values.
    """
    expr_map: dict[str, Any] = {}
    for field in PipelineConfig.DIST_FIELDS:
        expr_map[field] = getattr(config, field)

    graph = DistGraph(expr_map, seed=config.seed)
    resolved_values = graph.resolve_all()

    data = config.model_dump()
    for field in PipelineConfig.DIST_FIELDS:
        data[field] = resolved_values[field]

    resolved = PipelineConfig(**data)
    # Carry forward the original distribution expressions for the saver.
    resolved._dist_expressions.update(config._dist_expressions)
    return resolved


def load_config(
    cli_args: dict[str, Any] | None = None,
    config_file: str | None = None,
) -> PipelineConfig:
    """Load and resolve pipeline configuration.

    Priority chain: **defaults → config_file → cli_args**.

    Args:
        cli_args: CLI overrides as a flat dict (e.g. ``{"seed": 42}``).
        config_file: Path to a user YAML config file.

    Returns:
        A validated ``PipelineConfig`` with distribution strings resolved
        to sampled floats and ``_dist_expressions`` populated for the saver.
    """
    # 1. Project defaults
    merged = _load_yaml("config/pipeline/default.yaml")

    # 2. User config file
    if config_file is not None:
        merged.update(_load_yaml(config_file))

    # 3. CLI overrides (highest priority)
    if cli_args is not None:
        merged.update(cli_args)

    # 4. Validate
    config = PipelineConfig(**merged)

    # 5. Snapshot original distribution strings (for saver)
    _snapshot_expressions(config)

    # 6. Resolve distributions to sampled floats
    return _resolve_distributions(config)
