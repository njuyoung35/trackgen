# Architecture

## Overview

```
┌──────────┐    ┌──────────────┐    ┌──────────┐    ┌───────────┐
│  Config  │───→│   Geometry   │───→│  Export  │───→│  Raceline │
│  System  │    │  Generation  │    │  (CSV)   │    │  Bridge   │
└──────────┘    └──────────────┘    └──────────┘    └───────────┘
     │                │                  │                 │
     ▼                ▼                  ▼                 ▼
 PipelineConfig   TrackGeometry     CSV + YAML       f110.ini
 (Pydantic)       (dataclass)       files            + IPOPT
```

## Package Map

### `src/config/` — Configuration Subsystem

| Module | Purpose |
|--------|---------|
| `schema.py` | `PipelineConfig` — 9-field Pydantic model with `distparser` validation. Distribution strings (e.g. `"uniform(60, 90)"`) validated at load time. |
| `loader.py` | `load_config()` — priority chain: defaults → config file → CLI overrides. Uses `DistGraph` for seed-aware distribution resolution. |
| `saver.py` | `export_config()`, `make_default()` — YAML I/O preserving original distribution strings via `_dist_expressions` private attribute. |

### `src/geometry/` — Track Generation

| Module | Purpose |
|--------|---------|
| `types.py` | `TrackGeometry` — dataclass: centerline, outer/inner boundaries, half-widths. |
| `pipeline.py` | `generate_track()` — rejection-sampling loop: generate → validate → accept/reject. Validation checks: closed loop, simplicity, length, arena fit, minimum width. |
| `strategies/` | Generator implementations (see below). |

#### `src/geometry/strategies/` — Generator Package

```
strategies/
├── _abc.py          # CenterlineGenerator, BoundaryGenerator ABCs
├── _common.py       # fit_periodic_spline(), scale_to_length(), half_widths()
│
├── stadium.py       # StadiumGenerator — rounded rectangle + perturb + spline
├── moore_curve.py   # MooreCurveGenerator — closed Hilbert curve
├── hex_snake.py     # HexSnakeGenerator — hexagonal grid snake
├── poisson_tsp.py   # PoissonTSPGenerator — Poisson disk + 2-opt TSP
├── polar_growth.py  # PolarGrowthGenerator — angle walk + Bezier closure
├── convex_hull.py   # ConvexHullGenerator — hull + midpoint displacement
├── figure_eight.py  # FigureEightGenerator — lemniscate parametric
├── cloverleaf.py    # CloverleafGenerator — rose curve parametric
│
├── buffer_offset.py # BufferOffset — Shapely polygon buffer
└── normal_offset.py # NormalOffset — tangent/normal + fillet joins
```

**Pattern:** Each generator implements `generate(target_length_m, rng) → np.ndarray`.
The pipeline treats them as interchangeable — `generate_track(config, centerline_gen=X)`.

### `src/export.py` — CSV & Metadata Export

`export_track(geom, config, output_dir)` writes:
- `track-centerline.csv` — `x_m, y_m, w_tr_right, w_tr_left`
- `track-outer-boundary.csv` — `x_m, y_m`
- `track-inner-boundary.csv` — `x_m, y_m`
- `track-metadata.yaml` — seed, resolved params, bbox, timestamp

### `src/ini.py` — INI Generation

`generate_ini(config, output_dir)` — loads base `config/vehicle/f110.ini`, applies overrides from `config/optimizer/mapping.yaml`, writes `output_dir/f110.ini`.

### `src/raceline.py` — Optimizer Bridge

`run_raceline(track_csv, ini_path, output_dir)` — temporarily injects generated INI into vendor directory, calls `conda run python3 main_globaltraj_f110.py`, parses 7-column output, extracts optimized centerline.

## Data Flow

```
CLI args / Streamlit UI
        │
        ▼
   load_config()
        │
        ▼
   PipelineConfig  ←── Pydantic validation + DistGraph resolution
        │
        ▼
   generate_track(config, centerline_gen)
        │
        ├── centerline_gen.generate(target_len, rng)  →  np.ndarray (N, 2)
        │       │
        │       ├── waypoint preset (stadium, moore, hex, …)
        │       ├── fit_periodic_spline()
        │       └── scale_to_length()
        │
        ├── boundary_gen.generate(centerline, width, wall)  →  (outer, inner, w_r, w_l)
        │       │
        │       └── Shapely Polygon.buffer(±half_extent)
        │
        └── validation (closed, simple, length, arena, width)
                │
                ▼
           TrackGeometry
                │
        ┌───────┼───────┐
        ▼       ▼       ▼
   export_track   generate_ini   run_raceline
   (CSV+YAML)     (f110.ini)     (IPOPT)
```

## Key Design Decisions

1. **Presets over algorithms.** The initial waypoint topology matters far more than the spline refinement step. Eight presets provide shape diversity; the spline + scale step is generic glue.

2. **Rejection sampling over constrained generation.** Generate → validate → accept/reject is simpler than trying to guarantee validity during generation. Acceptance rate is high with the stadium preset (~70%).

3. **Polygon buffer over LineString buffer.** `Polygon.buffer()` correctly handles inset/outset for inner boundaries; `LineString.buffer(-d)` produces empty results for negative distances.

4. **Private `_dist_expressions` on PipelineConfig.** The loader snapshots original distribution strings before resolution so the saver can write them back — avoiding loss of user intent.

5. **`src`-layout with editable install.** Packages are `config`, `geometry`, `export`, etc. (not `src.config`). The `src/` directory is purely a packaging convention.

## Apps

| App | Purpose | Run with |
|-----|---------|----------|
| `apps/full_pipeline.py` | Production app — config, geometry, INI, raceline | `streamlit run apps/full_pipeline.py` |
| `apps/demo_algorithms.py` | Algorithm showcase — 9 tabs, all presets compared | `streamlit run apps/demo_algorithms.py` |
| `apps/demo_geometry.py` | Educational — step-by-step stadium visualization | `streamlit run apps/demo_geometry.py` |
| `notebooks/basic-full-pipeline.ipynb` | Full pipeline notebook with inline plots | VS Code / Jupyter |
| `src/main.py` | CLI entry point | `python -m src.main --seed 42` |
