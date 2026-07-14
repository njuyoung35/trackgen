"""Configuration subsystem for the track generation pipeline.

Public API
----------
- ``PipelineConfig`` — Pydantic model with distribution string validation.
- ``load_config`` — Load, merge, validate, and resolve configuration.
- ``export_config`` — Write config to YAML, preserving distribution strings.
- ``make_default`` — Overwrite ``default.yaml`` with backup.
"""

from config.loader import load_config
from config.saver import export_config, make_default
from config.schema import PipelineConfig

__all__ = ["PipelineConfig", "export_config", "load_config", "make_default"]
