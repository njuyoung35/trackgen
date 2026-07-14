# Changelog

All notable changes to TrackGen.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.0.1] — 2026-07-13

### Added

#### Config System
- `PipelineConfig` Pydantic model with distribution string validation via `distparser` (`src/config/schema.py`)
- `load_config()` with priority chain: defaults → file → CLI (`src/config/loader.py`)
- `export_config()` and `make_default()` with YAML export preserving distribution strings (`src/config/saver.py`)
- CLI entry point with `argparse` — `--config`, `--seed`, per-field overrides (`src/main.py`)

#### Track Geometry
- `TrackGeometry` dataclass (`src/geometry/types.py`)
- `generate_track()` orchestrator with rejection-sampling validation (`src/geometry/pipeline.py`)
- **8 centerline generator presets** (`src/geometry/strategies/`):
  - `StadiumGenerator` — rounded rectangle + spline + scale (primary)
  - `PolarGrowthGenerator` — angle-based walk + Bezier closure
  - `ConvexHullGenerator` — scipy ConvexHull + midpoint displacement
  - `MooreCurveGenerator` — closed-loop Hilbert variant
  - `HexSnakeGenerator` — hexagonal grid snake ordering
  - `PoissonTSPGenerator` — Poisson disk + 2-opt TSP
  - `FigureEightGenerator` — lemniscate parametric curve
  - `CloverleafGenerator` — rose curve parametric
- **2 boundary generators** (`src/geometry/strategies/`):
  - `BufferOffset` — Shapely polygon buffer
  - `NormalOffset` — tangent/normal offset with fillet joins

#### Export & Raceline Bridge
- CSV export: centerline, boundaries, metadata YAML (`src/export.py`)
- INI generation with `mapping.yaml`-based config overrides (`src/ini.py`)
- `run_raceline()` subprocess wrapper for vendored optimizer (`src/raceline.py`)

#### Streamlit Apps
- `apps/full_pipeline.py` — production app: config editing, track generation, INI, raceline optimization with plots
- `apps/demo_geometry.py` — educational demo: step-by-step stadium visualization (6 stages)
- `apps/demo_algorithms.py` — algorithm showcase: 9 tabs comparing all centerline + boundary methods

#### Research & Docs
- `research/reports/2026-07-13-track-geometry-algorithms.md` — 7 centerline + 3 boundary algorithms surveyed
- `research/reports/2026-07-13-waypoint-presets.md` — 7 preset topologies, 5 recommended
- Jupyter notebook: `notebooks/basic-full-pipeline.ipynb`

#### Testing
- 44 pytest tests covering schema validation, loader priority, saver export/make-default (`tests/`)

### Infrastructure
- `uv` package management, `ruff` linting, `setuptools` build
- `src`-layout package with editable install
- Conda environment for vendored raceline optimizer
