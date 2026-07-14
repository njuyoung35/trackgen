# Track Geometry Generation — Algorithm Research

## Executive Summary

**Recommended approach: Angle-based polar growth + cubic spline refinement + Shapely boundary**

| Requirement | How the recommended approach meets it |
|---|---|
| Closed loop | Loop closure enforced via spline C2 continuity at endpoints |
| Target length (60-90 m) | Arc-length tracking during growth; iterative re-parameterization post-spline |
| Controllable curvature | Direct angle-change constraints during polar growth |
| No self-intersection | Shapely `is_simple` validation + rejection sampling |
| Deterministic (seed) | All randomness through `numpy.random.Generator` with user seed |
| Python + numpy/scipy | Zero dependencies beyond numpy, scipy, shapely |
| Width 1.5 m+ | Passed as parameter to Shapely `buffer()`; validated post-generation |

---

## 1. Centerline Generation — Candidates

### 1.1 Angle-Based Polar Growth (Recommended)

**Source:** Novel synthesis; inspired by F1TENTH checkpoint navigation but with explicit curvature control.

**Algorithm:**
1. Initialize at origin with heading θ = 0.
2. For each step, choose Δθ from a bounded distribution (e.g. Uniform(−κ_max · ds, +κ_max · ds) where κ_max is maximum curvature).
3. Advance by step length ds along new heading.
4. Track cumulative arc length. When approaching target length L, enter closure phase:
   - Compute the vector back to origin.
   - Generate a smooth transition curve (e.g., cubic Bezier) that matches position + heading + curvature at both ends.
5. Fit a periodic cubic spline (scipy `CubicSpline` or `splprep` with `per=True`) through the raw waypoints.
6. Re-parameterize by arc length: resample N evenly-spaced points along the spline.
7. Scale uniformly to match target length L.

**Strengths:**
- Curvature control is direct: Δθ / ds = κ, so max κ is a hard parameter.
- Length control via adaptive step sizing or post-hoc scaling.
- Simple, stable — no optimization loops, no convex hull edge cases.
- Does not require a "good" initial guess (unlike optimization methods).

**Weaknesses:**
- Random walk may occasionally produce degenerate shapes (tight self-looping). Mitigated by curvature bounds + intersection checking + rejection.
- Closure transition may create a noticeable "seam" if not carefully blended.

**Implementation complexity:** Low. 150-200 lines of pure numpy/scipy.

---

### 1.2 Checkpoint-Based Steering (F1TENTH/CarRacing-v0)

**Source:** OpenAI Gym CarRacing-v0; F1TENTH `random_trackgen.py` ([DeepWiki](https://deepwiki.com/meraccos/f1tenth_reinforcement_learning/4.2-random-track-generation)).

**Algorithm:**
1. Place N checkpoints (default 16) in a circular pattern with random perturbations.
2. Start at checkpoint 0, heading toward checkpoint 1.
3. At each step:
   - Compute desired heading toward next checkpoint.
   - Adjust current heading by at most `TRACK_TURN_RATE` radians toward desired heading.
   - Advance by `TRACK_DETAIL_STEP`.
   - When within threshold distance of checkpoint, advance to next.
4. After generating a long path, search backward for two consecutive passes through the starting angle — the segment between them is the closed loop.
5. Validate: perpendicular distance between start and end ≤ threshold.

**Strengths:**
- Proven in production RL environments (F1TENTH, CarRacing-v0).
- Naturally produces flowing, race-track-like shapes.
- Deterministic with seed.

**Weaknesses:**
- Length control is indirect — you get whatever length the loop search finds.
- Curvature bounded by `TRACK_TURN_RATE` but only indirectly; actual κ = Δθ/ds can vary with step size.
- The backward loop search is fragile and can fail to find a valid loop.
- Scaling to Roboracer dimensions (8m × 22m arena, 60-90m track) requires re-tuning all parameters.

**Implementation complexity:** Low. Reference implementation exists in Python.

---

### 1.3 Convex Hull + Perturbation + Spline (Maciel/Gallostra)

**Source:** Gustavo Maciel (2013), ["Generating Procedural Racetracks"](https://www.gamedeveloper.com/programming/generating-procedural-racetracks); Juan Gallostra, ["Procedural Racetrack Generation"](https://bitesofcode.wordpress.com/2020/04/09/procedural-racetrack-generation/); [GitHub: juangallostra/procedural-tracks](https://github.com/juangallostra/procedural-tracks).

**Algorithm:**
1. Generate N random points in a bounded region.
2. Compute their convex hull.
3. For each pair of adjacent hull points, compute the midpoint and displace it by a random amount.
4. Push apart points to enforce minimum distance and minimum angle between consecutive triples.
5. Fit a spline through all points, forcing it through every point.

**Strengths:**
- Guaranteed convex-ish shape → track is always "reasonable" looking.
- Simple to understand and implement.
- Python reference implementation exists.

**Weaknesses:**
- **No length control at all.** The convex hull perimeter is not directly controllable.
- Results vary wildly with parameter choices; Gallostra notes "far from ideal."
- Convex hull inherently limits shape diversity — all tracks are convex-ish.
- Angle/distance push is an iterative fix-up, not guaranteed to converge.
- For 60-90m tracks in an 8m × 22m arena, the convex hull approach would need significant adaptation (the hull perimeter for random points in a rectangle is O(sqrt(N) · arena_perimeter), not easily tuned).

**Verdict:** Rejected for Roboracer due to lack of length control and arena-fit challenges.

---

### 1.4 Bezier Chain with Feature Templates (Hashu-CH)

**Source:** [GitHub: Hashu-CH/procedural-track-generator](https://github.com/Hashu-CH/procedural-track-generator).

**Algorithm:**
1. At difficulty < 0.65: chain together isolated feature segments (straight, curve, S-curve, chicane, hairpin) using Bezier curves.
2. At difficulty ≥ 0.65: generate non-overlapping continuous closed loops using splines.
3. Intersection checking between segments.

**Strengths:**
- Curriculum-based difficulty is elegant for RL training.
- Feature templates give semantic meaning to track sections.
- Python, numpy, scipy only.

**Weaknesses:**
- Template-based approach limits diversity — tracks look like sequences of known features.
- No explicit length control.
- Phase 1 (isolated segments) is irrelevant for Roboracer (we always need closed loops).
- The closed-loop phase (≥0.65) is described but not detailed in public code.

**Verdict:** Interesting for curriculum learning but over-structured for single-track generation. The feature-template concept could inspire optional post-hoc labeling of generated tracks.

---

### 1.5 Repulsive Curves (Yu et al. 2020)

**Source:** Yu, Schumacher, Crane, ["Repulsive Curves"](https://arxiv.org/abs/2006.07859), ACM TOG 2021.

**Algorithm:**
1. Define tangent-point energy E(γ) = ∫∫ (1/|γ(s) − γ(t)|² − 1/d_γ(s,t)²) ds dt, where d_γ is arc-length distance along curve.
2. This energy → ∞ as the curve approaches self-intersection.
3. Optimize via Sobolev-Slobodeckij gradient descent (preconditioned gradient for mesh-independent convergence).
4. Hierarchical multigrid for per-step efficiency.
5. Supports constraints: inextensibility (fixed length), obstacle avoidance.

**Strengths:**
- **Mathematical guarantee of no self-intersection** during optimization.
- Aesthetically pleasing local minima.
- Supports length constraints natively.
- Reference C++ implementation available.

**Weaknesses:**
- Heavy math: Sobolev spaces, multigrid, curvature flow — non-trivial to reimplement correctly.
- Computationally expensive per iteration (though multigrid helps).
- Requires a good initial curve; random initialization may converge to degenerate minima.
- C++ reference, not Python — porting is significant work.

**Verdict:** The gold standard for self-avoiding curve optimization but overkill for initial implementation. Worth revisiting if validation-based rejection proves too slow.

---

### 1.6 Metropolis-Hastings / MCMC Perturbation

**Source:** General procedural generation technique; similar to "domain randomization" in RL sim literature.

**Algorithm:**
1. Start with a simple closed shape (e.g., ellipse, rounded rectangle).
2. Apply random perturbations to control points.
3. Accept if constraints improve (length closer to target, no self-intersection, curvature bounds).
4. Repeat until convergence.

**Strengths:**
- Simple to implement.
- Can incorporate any constraint as part of acceptance criteria.

**Weaknesses:**
- Convergence is slow and unpredictable.
- Hard to guarantee termination within reasonable iterations.
- Results depend heavily on initial shape and perturbation strategy.

**Verdict:** Too slow and unpredictable for batch generation. Rejected.

---

### 1.7 Noise-Field Contouring

**Source:** Common in procedural terrain generation (Perlin/simplex noise → contour lines).

**Algorithm:**
1. Generate 2D noise field.
2. Find a closed contour at a specific noise level.
3. Smooth the contour.

**Strengths:**
- Simple concept.

**Weaknesses:**
- No control over contour length — you get whatever the noise field produces.
- Contours can have complex topology (multiple disconnected loops, "lakes" and "islands").
- Very indirect control over shape.

**Verdict:** Poor fit for precise track geometry. Rejected.

---

## 2. Boundary Generation

All credible approaches reduce to computing offset curves from the centerline. The choice is about how to handle self-intersection at tight corners.

### 2.1 Shapely Buffer (Recommended)

**Algorithm:**
1. Create `shapely.LineString` from centerline points.
2. `outer = line.buffer(half_width + wall_thickness)` — positive buffer.
3. `inner = line.buffer(-(half_width + wall_thickness))` — negative buffer.
4. Extract boundary coordinates from polygon exteriors.
5. For CSV export: at each centerline point, find closest point on outer/inner boundary.

**Edge cases:**
- At tight corners (κ · W > 1), the negative buffer can collapse or self-intersect. Shapely's buffer operation handles this by trimming the self-intersecting region, producing a valid (but narrower) polygon.
- If inner buffer disappears entirely (width too narrow for curvature), this is a hard constraint violation — reject the centerline.

**Implementation complexity:** Very low. Shapely does the heavy lifting.

---

### 2.2 Normal Offset with Fillet/Miter

**Algorithm:**
1. At each centerline point i:
   - Compute unit normal n_i (perpendicular to tangent).
   - Outer point: p_i + (w/2 + t) · n_i.
   - Inner point: p_i − (w/2 + t) · n_i.
2. Where adjacent offset segments self-intersect (detected via segment intersection test), apply a fillet arc or miter join.
3. The fillet radius must be ≤ the offset distance to prevent boundary collapse.

**Strengths:**
- Direct geometric control.
- Easy to specify join style (round/miter/bevel).

**Weaknesses:**
- Self-intersection detection and fillet generation is non-trivial to implement correctly.
- Shapely already does this internally.

**Verdict:** Use Shapely buffer instead; it implements this correctly and handles edge cases.

---

### 2.3 Signed Distance Field (SDF) + Contouring

**Algorithm:**
1. Rasterize centerline to a grid.
2. Compute signed distance from each grid cell to centerline.
3. Extract contours at ±(w/2 + t).

**Strengths:**
- Handles all topologies uniformly.
- Can produce occupancy grid directly.

**Weaknesses:**
- Grid resolution limits accuracy.
- Contour extraction produces jagged edges that need additional smoothing.
- Overkill for non-grid output.

**Verdict:** Useful if generating occupancy grids directly. For vector output, buffer is simpler.

---

## 3. Constraints & Validation

### Strategy: Post-hoc validation with rejection sampling

**Rationale:** For Roboracer (single/batch generation, not real-time), the simplest robust approach is:
1. Generate centerline.
2. Validate: closed loop, no self-intersection (`shapely.LineString.is_simple`), length within tolerance, minimum width preserved after buffering.
3. If validation fails, re-generate with a fresh seed.

**Why not constrained generation?**
- Constrained algorithms (repulsive curves, optimization-based) are more complex and still need validation.
- For our parameter ranges (60-90m in 8m×22m arena), the ratio of valid to invalid generations should be high with reasonable curvature bounds.
- If rejection rate is too high (>50%), add a "soft constraint" phase: detect the failure mode (e.g., self-intersection at turn 3) and locally re-perturb that region.

**Validation checks (in order of cost):**

| Check | Method | Cost |
|---|---|---|
| Closed loop | ‖start − end‖ < ε | O(1) |
| No self-intersection | `LineString.is_simple` | O(N log N) |
| Length within tolerance | ‖arc_length − target‖ / target < 2% | O(N) |
| Minimum width preserved | Inner buffer area > 0 | O(N log N) |
| Curvature within bounds | Finite-difference κ at each point | O(N) |
| Fits in arena | Bounding box ≤ 8m × 22m (with rotation) | O(N) |

---

## 4. Existing Libraries & Prior Art

### Python Libraries

| Library | Relevance | Notes |
|---|---|---|
| [shapely](https://shapely.readthedocs.io/) | **Critical** | Buffer, intersection, validation |
| [scipy.interpolate](https://docs.scipy.org/doc/scipy/reference/interpolate.html) | **Critical** | CubicSpline, splprep, arc-length reparameterization |
| [numpy](https://numpy.org/) | **Critical** | All numeric computation |
| [pyracetrack](https://github.com/Hoeppke/pyracetrack) | Low | Models 2D tracks for hand-design, not procedural generation |
| [trajectory-planning-helpers](https://pypi.org/project/trajectory-planning-helpers/) | Medium | Track interpolation, minimum curvature optimization — used by F1TENTH for post-processing |
| [InterpolatePy](https://pypi.org/project/InterpolatePy/) | Low | 20+ interpolation algorithms; scipy covers our needs |

### Reference Implementations

| Project | Language | Approach | Stars |
|---|---|---|---|
| [juangallostra/procedural-tracks](https://github.com/juangallostra/procedural-tracks) | Python | Convex hull + perturbation + spline | ~75 |
| [Zacros/procedural-tracks-dataset-generator](https://github.com/Zacros/procedural-tracks-dataset-generator) | Python | Fork of above + image export | ~15 |
| [Hashu-CH/procedural-track-generator](https://github.com/Hashu-CH/procedural-track-generator) | Python | Bezier chain + feature templates | 1 |
| [andrefpoliveira/race-track-generator](https://github.com/andrefpoliveira/race-track-generator) | Python | Convex hull variant | ~5 |
| [F1TENTH random_trackgen.py](https://deepwiki.com/meraccos/f1tenth_reinforcement_learning/4.2-random-track-generation) | Python | Checkpoint-based steering | Part of larger repo |
| [CarRacing-v0 (OpenAI Gym)](https://gymnasium.farama.org/environments/box2d/car_racing/) | Python | Checkpoint-based + Box2D collision | ~36k (gym) |
| [Repulsive Curves](https://github.com/icethrush/repulsive-curves) | C++ | Tangent-point energy optimization | Reference impl |

### Papers

- Yu, Schumacher, Crane. "Repulsive Curves." *ACM TOG* 40(4), 2021. [arXiv:2006.07859](https://arxiv.org/abs/2006.07859)
- Maciel, Gustavo. "Generating Procedural Racetracks." *Game Developer* (Gamasutra), Dec 2013. [Link](https://www.gamedeveloper.com/programming/generating-procedural-racetracks)
- SBGames 2021. "Procedural Generation of Isometric Racetracks Using Chain Code Algorithm." [PDF](https://www.sbgames.org/proceedings2021/ComputacaoFull/217347.pdf)
- IEEE 2025. "From Generation to Gameplay: Authoring Race Tracks With Repulsive Curves." [DOI:10.1109/…](https://ieeexplore.ieee.org/document/10965488)
- ScienceDirect 2024. "Comparative Analysis of Metaheuristic Algorithms for Procedural Race Track Generation." [DOI:10.1016/…](https://www.sciencedirect.com/org/science/article/pii/S194782832400002X)

---

## 5. Recommended Implementation Plan

### Phase 0: Dependencies
```toml
[project]
dependencies = [
    "numpy>=1.26",
    "scipy>=1.12",
    "shapely>=2.0",
]
```

### Phase 1: Centerline Generation (`src/centerline.py`)

```python
def generate_centerline(
    target_length_m: float,
    max_curvature: float = 0.5,       # rad/m (min turn radius ≈ 2m)
    step_size_m: float = 0.25,         # discretization step
    rng: np.random.Generator | None = None,
) -> np.ndarray:                       # shape (N, 2) — [x_m, y_m]
```

**Steps:**
1. Initialize at origin, heading 0, cumulative length 0.
2. Loop while cumulative length < target_length_m × 0.7:
   - Sample Δθ ~ Uniform(−max_curvature · step_size, +max_curvature · step_size).
   - Advance by `step_size` along new heading.
   - Record point.
3. Closure phase (remaining 30%):
   - Generate a cubic Bezier curve from current point back to origin.
   - Control points chosen to match position, heading, and curvature at both ends.
   - Append Bezier sample points to path.
4. Fit periodic cubic spline (scipy `CubicSpline` with `bc_type='periodic'`).
5. Re-parameterize: sample N = ceil(target_length / step_size) points at equal arc-length intervals.
6. Return `(N, 2)` array of [x_m, y_m].

**Arc-length computation:** Use scipy `CubicSpline.integrate()` or cumulative chordal distance with quadrature.

### Phase 2: Boundary Generation (`src/boundary.py`)

```python
def generate_boundaries(
    centerline: np.ndarray,             # (N, 2)
    drivable_width_m: float,
    wall_thickness_m: float,
) -> tuple[np.ndarray, np.ndarray]:    # (outer (M, 2), inner (M, 2))
```

**Steps:**
1. Create `shapely.LineString` from centerline.
2. `half_extent = drivable_width_m / 2 + wall_thickness_m`
3. `outer_poly = centerline_ls.buffer(half_extent)`
4. `inner_poly = centerline_ls.buffer(-half_extent)`
5. Extract exterior coordinates from each polygon.
6. Compute `w_tr_right` and `w_tr_left` at each centerline point by finding closest point on outer/inner boundaries and taking Euclidean distance (minus wall thickness).

### Phase 3: Validation (`src/validation.py`)

```python
def validate_track(
    centerline: np.ndarray,
    outer: np.ndarray,
    inner: np.ndarray,
    target_length_m: float,
    min_drivable_width_m: float,
) -> list[str]:  # empty = valid
```

### Phase 4: CSV Export (`src/export.py`)

Match the specified format: `track-centerline.csv` with columns `[x_m, y_m, w_tr_right, w_tr_left]`, no header.

---

## 6. Known Pitfalls

1. **Spline oscillation.** Cubic splines with many control points can oscillate (Runge phenomenon). Use `splprep` with smoothing parameter `s` to suppress oscillation, or use Catmull-Rom splines which don't overshoot.

2. **Buffer collapse at tight turns.** When curvature radius < half_width + wall_thickness, the inner buffer self-intersects and Shapely trims it — the track narrows at that corner. This is acceptable behavior as long as the remaining width ≥ `min_drivable_width_m`. If not, the centerline is rejected.

3. **Closure seam.** The transition from last waypoint back to origin can create a visible "kink" if only C0 continuity is enforced. The cubic Bezier closure ensures C2 continuity (position, tangent, curvature match at both ends).

4. **Length error accumulation.** Scaling the final spline uniformly changes curvature proportionally. If the spline is close to max curvature, scaling could push it past the limit. Mitigate by: (a) targeting slightly below max curvature during growth, (b) post-scaling curvature check + reject if violated.

5. **Arena fit.** A 60-90m track in an 8m × 22m arena means the track must fold back on itself many times (roughly 4-6 laps spiraling inward/outward). The polar growth approach handles this naturally since orientation wanders; the arena check ensures the bounding box fits with some rotation allowance.

---

## 7. References

1. Yu, C., Schumacher, H., & Crane, K. (2021). "Repulsive Curves." *ACM Transactions on Graphics*, 40(4). https://arxiv.org/abs/2006.07859
2. Maciel, G. (2013). "Generating Procedural Racetracks." *Game Developer*. https://www.gamedeveloper.com/programming/generating-procedural-racetracks
3. Gallostra, J. (2020). "Procedural Racetrack Generation." *Bites of Code*. https://bitesofcode.wordpress.com/2020/04/09/procedural-racetrack-generation/
4. juangallostra/procedural-tracks. https://github.com/juangallostra/procedural-tracks
5. F1TENTH random track generation. https://deepwiki.com/meraccos/f1tenth_reinforcement_learning/4.2-random-track-generation
6. Hashu-CH/procedural-track-generator. https://github.com/Hashu-CH/procedural-track-generator
7. OpenAI Gym CarRacing-v0. https://gymnasium.farama.org/environments/box2d/car_racing/
8. pyracetrack. https://github.com/Hoeppke/pyracetrack
9. trajectory-planning-helpers. https://pypi.org/project/trajectory-planning-helpers/
10. Shapely documentation. https://shapely.readthedocs.io/
11. SciPy interpolation. https://docs.scipy.org/doc/scipy/reference/interpolate.html
