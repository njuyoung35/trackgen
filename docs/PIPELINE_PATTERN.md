# Procedural Generation Pipeline — Abstract Pattern

## What We Built

TrackGen is a **racetrack generation pipeline**. But the architecture is
domain-agnostic — it's a reusable pattern for any procedural content
generation system that needs:

- **Configurable randomness** with deterministic reproducibility
- **Multiple interchangeable generation strategies**
- **Quality validation with rejection sampling**
- **Step-by-step visualization and export**

---

## The Pattern: Config → Preset → Refine → Validate → Export

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│  Config  │───→│  Preset  │───→│  Refine  │───→│ Validate │───→│  Export  │
│  (what)  │    │  (shape) │    │ (smooth) │    │ (check)  │    │  (save)  │
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
```

| Stage | Role | Domain-agnostic | Domain-specific (our example) |
|-------|------|-----------------|-------------------------------|
| Config | Declare what to generate | Pydantic model with distribution strings, seed, numeric params | Track length, width, friction |
| Preset | Provide initial topology | Waypoints, graph nodes, seed points | 8 presets: stadium, Hilbert curve, hex grid, Poisson disk, … |
| Refine | Turn rough topology into smooth output | Spline fitting, interpolation, scaling | `fit_periodic_spline()` + `scale_to_length()` |
| Validate | Reject bad outputs | Closed loop, simplicity, bounds, min size | Shapely `is_simple`, arena bbox, track width |
| Export | Persist in standard formats | CSV, YAML, mesh, image | `track-centerline.csv`, `track-metadata.yaml` |

---

## Key Architectural Decisions

### 1. Presets matter more than refinement

The initial topology determines 80% of the output quality. A good preset
(like our stadium shape) produces valid outputs with zero refinement.
Bad presets require heavy post-processing that fights the topology.

**Rule:** invest in diverse, high-quality presets. The refinement step
should be generic glue, not a fix for bad topology.

### 2. Rejection sampling over constrained generation

Generate → validate → accept/reject is simpler, more composable, and
easier to debug than trying to guarantee validity during generation.

```python
def generate(config, generator, max_attempts=200):
    for _ in range(max_attempts):
        output = generator.generate(config)
        if validate(output, config):
            return output
    raise RuntimeError(f"Failed in {max_attempts} attempts")
```

Works when acceptance rate is reasonable (>10%). If rejection rate is
too high, fix the preset, not the validator.

### 3. Strategy pattern for interchangeable generators

Each generator implements the same interface:

```python
class Generator(ABC):
    @abstractmethod
    def generate(self, target_length: float, rng: Generator) -> np.ndarray:
        ...
```

New generators are one file each, ~50–150 lines. The pipeline doesn't
care which one you use.

### 4. Probabilistic config via distribution strings

Instead of fixed values, parameters can be distribution expressions:

```yaml
track_length_m: "uniform(60, 90)"      # random 60-90m
friction_mu: "norm(loc=0.9, scale=0.05)"  # μ=0.9, σ=0.05
seed: 42                                # deterministic
```

This gives users the flexibility to express uncertainty without
changing the pipeline code. The config system validates distribution
syntax at load time, resolves values at run time, and preserves
original strings for export.

### 5. Step-by-step visualization for debugging

Every stage is inspectable. The demo apps show intermediate states
(raw waypoints, perturbed points, spline fit, scaled output) as
side-by-side plots. This turns a black-box generator into a
transparent, debuggable process.

---

## Applying This Pattern

To use this pattern for a new domain (e.g., terrain generation,
building layout, character design):

1. **Define your config model** — what parameters control the output?
2. **Design 2–3 presets** — what initial topologies work well?
3. **Write one refinement function** — spline, subdivision, smoothing.
4. **List validation checks** — what makes an output "valid"?
5. **Build the rejection loop** — generate → check → accept/reject.
6. **Add visualization** — show intermediate states for debugging.

The refinement step (`fit_periodic_spline()` + `scale_to_length()` in
our case) is often reusable across presets. The presets are where
domain creativity lives.

---

## Concrete Example: TrackGen

| Component | Implementation |
|-----------|---------------|
| Config | `PipelineConfig` — 9 fields, distparser validation, Pydantic |
| Presets | 8 generators in `src/geometry/strategies/` |
| Refine | `fit_periodic_spline()`, `scale_to_length()` in `_common.py` |
| Validate | `_validate_centerline()`, `_validate_boundaries()` in `pipeline.py` |
| Export | `export_track()` → CSV + YAML |
| Orchestrator | `generate_track()` — rejection loop with configurable max attempts |
| Visualization | `apps/demo_algorithms.py` — 9-tab interactive comparison |

### File count

- Config subsystem: 4 files, ~300 lines
- Geometry generators: 13 files, ~1,200 lines
- Export + bridge: 3 files, ~280 lines
- CLI + apps + notebook: 5 files, ~1,200 lines
- Tests: 3 files, ~340 lines (44 tests)

Total: ~3,300 lines of application code.
