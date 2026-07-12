# Features

## Core Capabilities

- **Modular Pipeline Architecture** – Each stage of the generation process is implemented as an interchangeable module, allowing easy replacement or customization at any step without affecting the rest of the pipeline.

- **Single Instance Generation** – Generate a complete track (centerline, boundaries, optimized racing line, metadata, and visualizations) from a single parameter set.

- **Batch Generation** – Generate multiple track instances in one run, with per-instance configuration overrides for parameter sweeps or statistical sampling.

- **Seeded Reproducibility** – All generation is deterministic given a random seed. Combined with a configuration file, this enables fully reproducible track generation across runs and environments.

## Interactive Exploration

- **Streamlit Dashboard** – A standalone web-based application that imports this project as a library and provides:
  - Real-time parameter adjustment with visual feedback
  - Interactive exploration of generated tracks
  - Export of generated assets on demand

## Optimization Integration

- **Racing Line Optimization** – Integrates the [Raceline-Optimization](https://github.com/CL2-UWaterloo/Raceline-Optimization) library (vendored at `PROJECT_ROOT/vendor/raceline-optimization`) to compute time-optimal racing lines for generated tracks, accounting for vehicle dynamics.