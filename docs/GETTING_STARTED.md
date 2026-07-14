# Getting Started

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) for package management
- [Conda](https://docs.conda.io/) (only needed for raceline optimization)

## Installation

```bash
cd trackgen
uv pip install -e .
```

## Verify

```bash
uv run python -c "from config import load_config; print(load_config().model_dump_json(indent=2))"
```

## Your First Track

### CLI

```bash
python -m src.main --seed 42 --track_length_m 60.0
```

Output: resolved config JSON with sampled distribution values.

### Streamlit (Interactive)

```bash
streamlit run apps/full_pipeline.py
```

1. Adjust config parameters in the sidebar
2. Click "Generate Track" — see the geometry plot
3. Click "Export CSVs" and "Generate INI"
4. Click "Run Optimizer" (requires raceline Conda env, 3–6 min)
5. View optimized racing line vs reference comparison

### Streamlit (Algorithm Demo)

```bash
streamlit run apps/demo_algorithms.py
```

Compare all 8 centerline presets + 2 boundary methods side-by-side with
interactive parameter sliders and step-by-step visualizations.

### Jupyter Notebook

Open `notebooks/basic-full-pipeline.ipynb` in VS Code or Jupyter Lab.
Runs the full pipeline with inline plots.

## Raceline Optimization Setup

The optimizer is vendored as a git submodule. To use it:

```bash
# Set up the Conda environment (one-time)
cd vendor/raceline-optimization
conda create --prefix ./.conda python=3.8
conda activate ./.conda
pip install -r requirements.txt

# Back in project root, run the full pipeline
python -m src.main --seed 42
```

The `run_raceline()` function automatically injects the generated `f110.ini`
into the optimizer's `params/` directory, runs the solver, and restores
the original on completion.

## Configuration

### Default parameters

Edit `config/pipeline/default.yaml` or use the Streamlit "Make Default" button.

### Distribution strings

Probabilistic parameters use `distparser` syntax:

```yaml
track_length_m: "uniform(60, 90)"           # min=60, max=90
wall_thickness_m: "norm(loc=0.25, scale=0.025)"  # μ=0.25, σ=0.025
```

Supported distributions: `uniform`, `norm`, `beta`, `gamma`, `exponential`, and any scipy distribution.

Bound keywords (`min=`, `max=`) on distributions are enforced at resolve time.

### CLI overrides

```bash
python -m src.main \
  --config config/pipeline/experiment-01.yaml \
  --seed 42 \
  --track_length_m "uniform(70, 100)" \
  --v_max_mps 20.0
```

## Generating Tracks Programmatically

```python
from config import load_config
from geometry import generate_track, PolarGrowth
from export import export_track

cfg = load_config(cli_args={"seed": 42, "track_length_m": 60.0})
geom = generate_track(cfg, centerline_gen=PolarGrowth())
export_track(geom, cfg, "output/my_track")
```

Change `PolarGrowth()` to any generator from `geometry.strategies`:
`MooreCurveGenerator()`, `HexSnakeGenerator()`, `PoissonTSPGenerator()`, etc.

## Running Tests

```bash
uv pip install -e ".[dev]"
uv run pytest tests/ -v
```
