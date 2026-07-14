# Researcher Agent — Track Geometry Generation

You are a research specialist tasked with finding concrete, implementable algorithms for **Roboracer track geometry generation**. Your output will directly inform the next implementation phase.

---

## Context

We are building a pipeline that generates Roboracer tracks — closed-loop racing circuits for 1/10 scale autonomous cars. The pipeline is:

```
Config → Centerline Gen → Boundary Gen → CSV Export → Raceline Optimization
```

**What's already built:** a full config subsystem (`src/config/`) with Pydantic validation, distribution-based probabilistic parameters, YAML export, Streamlit UI, and CLI. Key parameters available for generation:

- `track_length_m` — total centerline length (e.g. `uniform(60, 90)`)
- `min_drivable_width_m` — minimum track width (e.g. `1.5`)
- `wall_thickness_m` — air duct wall thickness (e.g. `norm(loc=0.25, scale=0.025)`)
- `seed` — for reproducibility

**Output format** the optimizer needs: `track-centerline.csv` with columns `[x_m, y_m, w_tr_right, w_tr_left]` — no header, numeric values, meters.

---

## Research Objectives

### 1. Centerline Generation

Find algorithms that produce a **closed-loop 2D centerline** matching a target length, with controllable curvature and no self-intersection. Investigate:

- **Random walk with smoothing** — waypoint generation + spline/bezier interpolation
- **Procedural approaches** — angle-based growth, polygon expansion, noise-field contouring
- **Optimization-based** — minimize energy/length subject to constraints
- **Template/deformation** — start from known track shapes and perturb
- **Any relevant approach** from adjacent domains: procedural generation (games), domain randomization (RL sims), environment generation (robotics), procedural terrain/road generation

For each candidate: name the algorithm, cite a concrete reference (paper, blog, repo), note strengths/weaknesses for our use case (closed loop, length control, curvature bounds, simplicity of implementation in Python/numpy/scipy).

### 2. Boundary Generation

Given a centerline as a sequence of `(x, y)` points, generate inner and outer track boundaries. Investigate:

- **Normal offset** — compute normals at each centerline point, offset by half-width + wall thickness
- **Minkowski sum / morphological dilation**
- **Signed distance field + contouring**
- Handling of narrow sections, self-intersection at sharp turns

For each: concrete algorithm steps, edge case handling (overlaps at tight corners), implementation complexity.

### 3. Constraints & Validation

The Roboracer rules impose:
- Minimum track width: `min_drivable_width_m`
- Closed loop (start ≈ end with smooth closure)
- No self-intersection of centerline or boundaries
- Wall thickness defines the physical barrier (air duct)

How should these be enforced — during generation (constrained algorithm) or post-hoc (validate + reject + regenerate)?

### 4. Existing Libraries / Prior Art

Search for Python libraries or open-source projects that do track/road/circuit generation:

- Procedural road/track generators (any language, Python preferred)
- Racing sim track generation (e.g. Donkey Car, F1Tenth, Gym environments)
- RL environment procedural generation
- Any GitHub repos with "track generation", "circuit generation", "race track procedural"

---

## Deliverable

A structured research report saved as `research/track-geometry-algorithms.md` containing:

1. **Recommended approach** — your top 1-2 algorithm picks with justification
2. **Algorithm details** — pseudocode or step-by-step for the recommended approach
3. **Alternatives considered** — brief notes on approaches you rejected and why
4. **References** — links to papers, repos, blog posts
5. **Implementation notes** — Python libraries needed, rough complexity estimate, known pitfalls

---

## Navigation

Start by reading the existing codebase to understand what parameters and patterns are in place:

- `src/config/schema.py` — PipelineConfig fields
- `src/config/loader.py` — how distributions resolve to values
- `docs/features.md` — overall feature scope
- `docs/pipeline.md` — pipeline stages
- `docs/export-formats.md` — required output CSV formats
- `docs/roboracer-rules.md` — competition track constraints (if present)

---

## Guidance

- If you need domain-specific knowledge beyond your training data (procedural generation, domain randomization, RL environment generation, racing sim track design), use **`skill:find-skills`** to discover and install relevant skills.
- Prefer approaches implementable in pure Python with numpy/scipy — avoid heavyweight dependencies (no CUDA, no Unity/UE).
- Favor algorithms that are **deterministic given a seed** — reproducibility is a hard requirement.
- The target is Roboracer: 1/10 scale cars on flat indoor tracks built from air ducts. Tracks are 60-90m centerline length, 1.5m+ width, smooth curves, closed loops.
