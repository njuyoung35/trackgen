# Researcher Agent — Waypoint Preset Topologies

You are a research specialist. Your task: find **concrete, implementable algorithms** for generating diverse initial waypoint topologies (presets) for closed-loop track centerlines. Your output will directly inform the next implementation phase.

---

## Context

We are building a Roboracer track generation pipeline. An earlier research phase recommended angle-based polar growth for centerlines, but implementation revealed a critical insight:

> **The initial waypoint topology (preset) matters far more than the refinement algorithm.**

Our most successful approach so far is the **stadium preset** — placing waypoints evenly along a rounded rectangle, perturbing them with Gaussian noise, then fitting a periodic spline. This works because the stadium provides a valid, non-self-intersecting initial shape that naturally fits the 8 m × 22 m arena.

The refinement step (spline fitting + scaling) is generic — it works on ANY waypoint set. The real creative work is designing good presets.

---

## Key Constraints

- **Closed loop** — start and end must connect smoothly
- **Arena bounds** — must fit within 8 m × 22 m (Roboracer)
- **Target length** — 60–90 m centerline (post-scaling is acceptable)
- **Non-self-intersecting** — or nearly so (minor intersections can be rejected via sampling)
- **Deterministic with seed** — all randomness through `numpy.random.Generator`
- **Python + numpy/scipy** — no heavy dependencies
- **"Perturb rather than smooth"** — prefer waypoint perturbation over aggressive spline smoothing. The spline should follow the waypoints, not fight them.

---

## Preset Categories to Research

For each category, find **concrete algorithms** with pseudocode or step-by-step descriptions. Compare: implementation complexity, shape diversity, arena fit, and suitability for 60–90 m tracks.

### 1. Space-Filling Curves

- **Hilbert curve** — map a 1D walk along a Hilbert curve into the arena, then close the loop. Can control length by walking more/fewer iterations.
- **Moore curve** — closed-loop variant of Hilbert.
- **Peano / Sierpinski curves** — other space-filling options.
- How to parameterize iteration depth vs. target length?

### 2. Fractal / Recursive Subdivision

- **Koch snowflake** — start with a simple polygon, recursively subdivide edges.
- **Dragon curve** — recursive folding.
- **L-system** — Lindenmayer systems for organic shapes.
- Can length be controlled by recursion depth?

### 3. Random Point Sampling + Ordering

- **Poisson disk sampling** — well-spaced random points in arena → TSP ordering → closed loop.
- **Latin hypercube / stratified sampling** — grid-jittered points.
- **Blue noise** — visually pleasing point distributions.
- How to order points for a simple (non-self-intersecting) closed loop? Convex hull + insertion? TSP + 2-opt? Nearest-neighbor with crossing removal?

### 4. Hexagonal Grid

- Place points on a hexagonal lattice within the arena.
- Connect them in a Hamiltonian cycle (snake, spiral, or random walk on the dual graph).
- Naturally produces 60° and 120° angles — good for race tracks?

### 5. Rectangular / Polar Grids

- **Rectangular snake** — the "hairpin" pattern we prototyped: parallel lanes across the arena, connected by U-turns at alternating ends. This nearly worked but had turn-radius issues.
- **Spiral** — start at arena edge, spiral inward/outward. Connect inner end to outer start.
- **Concentric rings** — nested rounded rectangles connected by radial segments.
- **Figure-8 / cloverleaf** — two or more loops connected at a crossing.

### 6. Voronoi / Graph-Based

- Random seed points → Voronoi diagram → extract a closed path along cell edges.
- Delaunay triangulation → extract a Hamiltonian cycle.
- How to control path length?

### 7. Physical Simulation

- **Spring-mass / elastic band** — place random points, connect them, let physics relax into a smooth closed curve.
- **Snake / active contour** — energy-minimizing curve with length + curvature + self-avoidance terms.
- Computationally heavier but produces organic shapes.

---

## Deliverable

A structured research report saved as `research/reports/2026-07-13-waypoint-presets.md` containing:

1. **Recommended presets** — top 3–5 approaches with justification (why each is worth implementing)
2. **Algorithm details** — pseudocode or step-by-step for each recommended approach, including parameterization (how to control length, density, shape)
3. **Perturbation strategy** — for each preset, how to add controlled randomness without breaking topology
4. **Strengths/weaknesses table** — arena fit, shape diversity, simplicity, length control, self-intersection risk
5. **References** — papers, repos, blog posts
6. **Implementation priority** — which to implement first, second, third (justify)

---

## Navigation

Relevant codebase context:

- `src/geometry/strategies/stadium.py` — the working stadium preset (study this for the "perturb then spline" pattern)
- `src/geometry/strategies/polar_growth.py` — angle-based walk (partially works, struggles with arena fit)
- `src/geometry/strategies/convex_hull.py` — ConvexHull + midpoint perturbation
- `src/geometry/strategies/_common.py` — `fit_periodic_spline()`, `scale_to_length()` — these are the generic refinement step that works on any waypoint set
- `research/reports/2026-07-13-track-geometry-algorithms.md` — previous research on centerline + boundary algorithms
- `docs/roboracer-rules.md` — competition track constraints

---

## Guidance

- If you need domain knowledge beyond your training data (space-filling curves, procedural generation, computational geometry), use **`skill:find-skills`** to discover and install relevant skills.
- Prefer approaches implementable in pure Python with numpy/scipy/shapely.
- Favor algorithms that are deterministic given a seed.
- The target is Roboracer: 1/10 scale cars on flat indoor tracks built from air ducts. Tracks are 60–90 m centerline length, 1.5 m+ width, smooth curves, closed loops, in 8 m × 22 m arena.
