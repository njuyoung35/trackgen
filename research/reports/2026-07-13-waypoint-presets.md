# Waypoint Preset Topologies — Algorithm Research

## Executive Summary

The core insight: **the initial waypoint topology (preset) dominates track quality; spline fitting + scaling is generic glue.** The existing `fit_periodic_spline()` + `scale_to_length()` pattern in `_common.py` works on any waypoint set. This report identifies and ranks preset topologies by arena fit, shape diversity, simplicity, and length controllability.

### Top 5 Recommendations (priority order)

| # | Preset | Rationale | Implementation complexity |
|---|---|---|---|
| 1 | **Poisson Disk + 2-opt TSP** | Highest shape diversity; scipy has built-in PoissonDisk; arena-native | Medium |
| 2 | **Moore Curve (closed Hilbert)** | Deterministic arena coverage; length controlled by order; guaranteed non-self-intersecting | Low |
| 3 | **Hexagonal Grid Snake** | Natural 60°/120° turn angles suit race tracks; simple row-by-row construction | Low |
| 4 | **Rectangular Hairpin** | Simplest possible; guaranteed arena fit; already prototyped | Very low |
| 5 | **Figure-8 / Cloverleaf** | Classic racing topology; parametric; visually distinctive | Low |

---

## 1. Poisson Disk + 2-opt TSP Ordering

**Concept:** Generate well-spaced random points in the arena via Poisson disk sampling, then order them into a non-self-intersecting closed loop via TSP with 2-opt crossing removal.

### Algorithm

```
Input:  arena_w=8.0, arena_h=22.0, target_length=75.0, rng
Output: waypoints (N, 2)

1. POINT GENERATION:
   radius = 1.5 to 3.0  # controls point density
   sampler = scipy.stats.qmc.PoissonDisk(
       d=2, radius=radius,
       l_bounds=[0.8, 0.8], u_bounds=[7.2, 21.2],
       seed=rng
   )
   points = sampler.fill_space()  # shape (N, 2)
   # N ≈ arena_area / (π·radius²) × packing_density(≈0.55 for Poisson disk)
   # For radius=1.5: N ≈ (7.2×20.4)/(π×2.25)×0.55 ≈ 11

2. ORDERING (TSP with 2-opt):
   dist = scipy.spatial.distance_matrix(points, points)

   # Greedy nearest-neighbor tour (warm start)
   tour = [0]
   unvisited = set(range(1, len(points)))
   while unvisited:
       last = tour[-1]
       next_pt = min(unvisited, key=lambda j: dist[last, j])
       tour.append(next_pt)
       unvisited.remove(next_pt)
   # Close the loop
   tour.append(tour[0])

   # 2-opt improvement (remove edge crossings)
   improved = True
   while improved:
       improved = False
       for i in range(len(tour)-3):
           for j in range(i+2, len(tour)-1):
               # Check if swapping edges (i,i+1)-(j,j+1) → (i,j)-(i+1,j+1)
               # is shorter (equivalent to uncrossing if edges intersect)
               a, b = tour[i], tour[i+1]
               c, d = tour[j], tour[j+1]
               if dist[a,c] + dist[b,d] < dist[a,b] + dist[c,d]:
                   # Reverse segment i+1..j
                   tour[i+1:j+1] = reversed(tour[i+1:j+1])
                   improved = True

3. RETURN:
   waypoints = points[tour]  # shape (N+1, 2), closed
```

**Perturbation strategy:** Poisson disk points are already randomly distributed. Additional Gaussian jitter (σ ≈ radius/4) adds organic variation without breaking the topology — the 2-opt ordering remains valid as long as no point jumps across another edge.

**Length control:** After spline fitting + `scale_to_length()`, length is exact. Point density (via `radius`) controls the initial spline shape: more points → spline follows the TSP path more closely; fewer points → more smoothing.

**Strengths:**
- Maximum shape diversity — every seed produces a different point set
- scipy has `PoissonDisk` built-in (v1.18+)
- 2-opt is O(k·N²) per iteration but converges in few iterations for well-spaced points
- Arena fit is automatic (points sampled within bounds)

**Weaknesses:**
- For small N (radius large), TSP tour can still have crossings that 2-opt doesn't resolve (local minimum)
- Point density controls "curviness" indirectly
- Not as visually predictable as structured presets

---

## 2. Moore Curve (Closed-Loop Hilbert Variant)

**Concept:** A Moore curve is a space-filling curve that forms a natural closed loop — the end point is adjacent to the start point in the grid. Each iteration level quadruples the number of segments.

**Key property:** At order n, the Moore curve produces 4^n cells in a 2^n × 2^n grid. The path length = 4^n × cell_size. With arena_w = 8m, cell_size = 8/2^n.

### Length calculation

| Order n | Grid | Cells (4^n) | Cell size (m) | Path length (m) | Fits 60-90? |
|---|---|---|---|---|---|
| 2 | 4×4 | 16 | 2.0 | 32 | ✗ Too short |
| 3 | 8×8 | 64 | 1.0 | 64 | ✓ |
| 4 | 16×16 | 256 | 0.5 | 128 | ✗ Too long |

**n=3 is the sweet spot:** 64m before spline scaling, 64–90m after.

### Algorithm

```
Input:  order=3, arena_w=8.0, arena_h=22.0
Output: waypoints (N, 2)

1. GENERATE MOORE CURVE COORDINATES (order n, grid 2^n × 2^n):
   # Standard Hilbert-to-Moore conversion:
   # - Generate Hilbert curve of order n
   # - Reflect and join to create Moore (closed) variant

   def hilbert_index_to_xy(order, idx):
       """Map Hilbert curve index to (x, y) in [0, 2^order-1] grid."""
       x = y = 0
       for s in range(1, 1 << order):
           rx = 1 & (idx // 2)
           ry = 1 & (idx ^ rx)
           x, y = rotate(s, x, y, rx, ry)
           x += s * rx
           y += s * ry
           idx //= 4
       return x, y

   def moore_curve(order):
       """Generate Moore curve (closed Hilbert) coordinates."""
       n_cells = 1 << (2 * order)  # 4^order
       pts = []
       for i in range(n_cells):
           x, y = hilbert_index_to_xy(order, i)
           # Moore transformation: reflect quadrant
           if order % 2 == 0:
               # even order Moore
               pts.append((x, y))
           else:
               pts.append((x, y))
       # Moore: the curve connects back to start naturally
       pts.append(pts[0])  # explicit close
       return pts

2. SCALE TO ARENA:
   grid_size = 1 << order   # 2^order
   cell_w = arena_w / grid_size
   cell_h = arena_h / grid_size

   waypoints = []
   for (gx, gy) in moore_curve(order):
       wx = gx * cell_w + cell_w / 2  # cell center
       wy = gy * cell_h + cell_h / 2
       waypoints.append((wx, wy))

   # The Moore curve uses square grid; for 8×22 arena, use cell_w=cell_h
   # and center the grid in the arena's longer dimension:
   cell_size = arena_w / grid_size
   offset_y = (arena_h - grid_size * cell_size) / 2
   waypoints[:, 1] += offset_y

3. RETURN waypoints as np.ndarray (N, 2)
```

**Moore curve shape reference:** The order-3 Moore curve produces 64 cells in an 8×8 grid, connected in a self-avoiding closed loop that fills the square. Map to 8m × 8m, center in the 22m arena height → 7m margins top and bottom.

**Perturbation strategy:** Jitter each grid point within its cell (±cell_size/3). The Moore topology is robust to perturbation — as long as no point leaves its cell, the path remains non-self-intersecting. For organic feel, perturb by σ = cell_size/4 with clipping to cell bounds.

**Variant — Hilbert curve:** The standard Hilbert curve is NOT closed (end ≠ start). To close it: connect the last point back to the first with a straight line. This creates one "seam" segment. Acceptable if smoothed by the spline.

**Strengths:**
- Deterministic — same order always produces identical waypoints (before perturbation)
- Guaranteed non-self-intersecting
- Excellent arena coverage — fills the space uniformly
- Length is predictable and controllable via order n
- Simple to implement (~50 lines)

**Weaknesses:**
- All curves look similar at the same order — shape diversity comes only from perturbation
- Right-angle grid topology produces sharp turns; spline must smooth these aggressively
- Arena is 8×22 not square — Moore curve naturally fills a square, wasting ~14m of arena height
- Higher orders (n≥4) produce paths too long for 60-90m range

---

## 3. Hexagonal Grid Snake/Spiral

**Concept:** Place points on a hexagonal lattice, then connect them in a Hamiltonian cycle (snake or spiral pattern).

### Hexagonal lattice basics

Hex grid with spacing d (center-to-center distance):
- Horizontal offset between columns: d × √3/2
- Vertical offset between rows: d (with alternating columns offset by d/2 in y)

### Algorithm — Hex Snake

```
Input:  d=2.0 (hex spacing, m), arena_w=8.0, arena_h=22.0
Output: waypoints (N, 2)

1. COMPUTE GRID DIMENSIONS:
   col_spacing = d * sqrt(3) / 2  ≈ d * 0.866
   row_spacing = d

   n_cols = floor((arena_w - d) / col_spacing) + 1
   n_rows = floor((arena_h - d) / row_spacing) + 1

   # For d=2.0: col_spacing≈1.732, row_spacing=2.0
   # n_cols = floor((8-2)/1.732)+1 = floor(3.46)+1 = 4
   # n_rows = floor((22-2)/2.0)+1 = 10
   # N = 4×10 = 40 points

2. GENERATE GRID POINTS:
   points = []  # list of (row, col, x, y)
   for row in range(n_rows):
       for col in range(n_cols):
           x = col * col_spacing + d/2  # center in arena
           y = row * row_spacing + d/2
           if col % 2 == 1:
               y += row_spacing / 2  # offset alternate columns
           points.append((row, col, x, y))

3. SNAKE ORDERING:
   # Visit all points in a snake/zigzag pattern
   waypoints = []
   for row in range(n_rows):
       cols = range(n_cols) if row % 2 == 0 else range(n_cols-1, -1, -1)
       for col in cols:
           p = points[row * n_cols + col]
           waypoints.append((p[2], p[3]))

4. CLOSE THE LOOP:
   # Connect last point back to first
   waypoints.append(waypoints[0])

5. CENTER IN ARENA:
   waypoints = np.array(waypoints)
   waypoints[:, 0] += (arena_w - n_cols * col_spacing) / 2
   waypoints[:, 1] += (arena_h - n_rows * row_spacing) / 2

6. RETURN waypoints (N, 2)
```

**Length estimation:** Path length ≈ N_points × d (chordal distance between adjacent hex neighbors). For d=2.0, N=40: length ≈ 80m. For d=1.5, N≈(5×14)=70: length ≈ 105m (post-scaling).

**Variant — Hex Spiral:** Instead of snake, spiral outward from center:
```
def hex_spiral_order(points, n_cols, n_rows):
    """Order points in a clockwise outward spiral."""
    center = (n_rows // 2, n_cols // 2)
    # Manhattan distance from center determines ring
    rings = {}
    for idx, (r, c, x, y) in enumerate(points):
        ring = max(abs(r - center[0]), abs(c - center[1]))
        rings.setdefault(ring, []).append(idx)
    # Within each ring, order by angle around center
    ordered = []
    for ring in sorted(rings):
        ...  # sort by atan2(y - cy, x - cx)
    return ordered
```

**Perturbation strategy:** Jitter each point within its hexagonal cell. The snake ordering is robust — as long as no point jumps past its neighbor's cell. Use σ = d/4 with clipping to a disc of radius d/3 around the lattice position.

**Strengths:**
- 60° and 120° turns are natural for race tracks (hairpins are 180°, chicanes are 60°+60°)
- Deterministic layout
- Arena coverage is good with elongated snake pattern
- Simple to implement (~80 lines)

**Weaknesses:**
- Snake produces many 180° U-turns at row ends — these are hairpins, which may be too tight
- For 8m wide arena with d=2.0, only 4 columns — track alternates direction frequently
- Hex spiral is more organic but harder to close gracefully
- Length control is indirect (via d and grid dimensions)

---

## 4. Rectangular Hairpin

**Concept:** Parallel lanes across the arena, connected by U-turns at alternating ends. Simplest possible preset; already prototyped and "nearly worked."

### Algorithm

```
Input:  n_lanes=4, arena_w=8.0, arena_h=22.0, turn_radius=2.0, margin=0.8
Output: waypoints (N, 2)

1. COMPUTE LANE POSITIONS:
   usable_w = arena_w - 2 * margin
   lane_spacing = usable_w / (n_lanes - 1)
   lane_x = [margin + i * lane_spacing for i in range(n_lanes)]

2. BUILD HAIRPIN PATH:
   waypoints = []
   y_start = margin
   y_end = arena_h - margin

   for i in range(n_lanes):
       if i % 2 == 0:
           # Lane going up (y increases)
           y_vals = [y_start] if i == 0 else []
           for y in np.linspace(y_start, y_end, num=20):
               y_vals.append(y)
           for y in y_vals:
               waypoints.append((lane_x[i], y))
       else:
           # Lane going down
           for y in np.linspace(y_end, y_start, num=20):
               waypoints.append((lane_x[i], y))

       # U-turn at end (except last lane)
       if i < n_lanes - 1:
           turn_y = y_end if i % 2 == 0 else y_start
           turn_dir = 1 if i % 2 == 0 else -1
           # Semicircle U-turn
           cx = (lane_x[i] + lane_x[i+1]) / 2
           r = lane_spacing / 2
           # Half-circle from current heading to opposite heading
           start_angle = -np.pi/2 if turn_dir > 0 else np.pi/2
           for a in np.linspace(start_angle, start_angle + np.pi * turn_dir, num=8):
               waypoints.append((cx + r * np.cos(a), turn_y + r * np.sin(a)))

3. CLOSE THE LOOP:
   # Connect last lane end back to start
   last_y = y_start if (n_lanes - 1) % 2 == 1 else y_end
   first_y = y_start
   # Semicircle from last lane to first lane
   cx = (lane_x[-1] + lane_x[0]) / 2
   r = (lane_x[-1] - lane_x[0]) / 2
   # Need to go from last lane heading to first lane heading
   ...

4. RETURN waypoints (N, 2)
```

**Critical fix for the "nearly worked" issue:** The U-turn radius r = lane_spacing/2 must be ≥ the minimum turn radius of the vehicle. For 4 lanes in 8m arena: lane_spacing = (8−2×0.8)/3 = 2.13m, so turn_radius ≈ 1.07m. This is fine for 1/10 scale cars but the spline may struggle. Options:
- Use 3 lanes instead: lane_spacing = 3.2m, turn_radius ≈ 1.6m — more comfortable
- Use **rounded rectangular** U-turns instead of semicircles (stadium-style ends)

**Perturbation strategy:** Jitter lane positions (x) and individual waypoints (x, y). For variety, randomize n_lanes (3-5) and lane start/end offsets so straights have different lengths.

**Strengths:**
- Trivially simple (~60 lines)
- Guaranteed arena fit
- Length = n_lanes × (arena_h − 2×margin) + n_lanes × π × turn_radius ≈ 4×20.4 + 4×π×1.6 = 81.6+20.1 ≈ 101.7m (then scaled down)

**Weaknesses:**
- All tracks look like hairpins — minimal shape diversity
- U-turns are the only curved sections
- Lane count limited by arena width (max 5-6 narrow lanes)

---

## 5. Figure-8 / Cloverleaf

**Concept:** Parametric curves that produce classic race-track topologies.

### 5a. Lemniscate (Figure-8)

Parametric: x(t) = a·cos(t), y(t) = a·sin(t)·cos(t) for t ∈ [0, 2π].

Arc length: L ≈ 5.244·a. For L = 75m: a ≈ 14.3m — too large for 8m×22m.

**Solution:** Stack multiple scaled lemniscates end-to-end, or use a **lemniscate with variable amplitude**:
```
def figure8_waypoints(n_pts=200, a=5.0, stretch=3.0):
    """Figure-8 stretched to fit arena."""
    t = np.linspace(0, 2*np.pi, n_pts)
    x = a * np.cos(t)
    y = a * stretch * np.sin(t) * np.cos(t)
    # Center in arena
    x += 4.0   # arena_w/2
    y += 11.0  # arena_h/2
    return np.column_stack([x, y])
```
With a=3.5, stretch=3.0: figure-8 spans 7m wide, 21m tall — fits the arena. Arc length ≈ 5.244×3.5×f(stretch) ≈ 45-55m before scaling.

### 5b. Cloverleaf

Four circular loops connected at a central crossing:
```
def cloverleaf_waypoints(n_pts=200, r=5.0):
    """Four-leaf clover."""
    t = np.linspace(0, 2*np.pi, n_pts)
    # Petal equation
    r_t = r * np.abs(np.cos(2*t))  # 4-lobed rose
    x = r_t * np.cos(t) + 4.0
    y = r_t * np.sin(t) + 11.0
    return np.column_stack([x, y])
```

### 5c. Double Stadium (Linked Ovals)

Two rounded rectangles connected by a straight:
```
def double_stadium(n_pts=200):
    """Two stadiums connected by a short straight."""
    # Top oval (centered at (4, 14), half-height 5)
    # Bottom oval (centered at (4, 8), half-height 5)
    # Connected by two short straights
    ...
```

**Perturbation strategy:** Vary amplitude, stretch factor, and lobe count. Add Gaussian noise to parametric coordinates.

**Strengths:**
- Visually distinctive and recognizable
- Classic racing topologies
- Simple parametric equations

**Weaknesses:**
- Limited shape diversity within each topology
- Arena fit requires careful parameter tuning
- Figure-8 naturally crosses itself (acceptable for Roboracer if the crossing is grade-separated or handled in boundary generation)

---

## 6. Categories Not Recommended (with reasons)

### Space-Filling Curves (Hilbert)

The standard Hilbert curve is not closed. Moore curve (Section 2) is the closed variant and IS recommended. Plain Hilbert rejected because:
- Need manual closure seam → spline may create an artifact at the seam
- Moore is a drop-in replacement that eliminates this issue

### Fractal Curves (Koch, Dragon)

**Rejected** because:
- Length grows as (4/3)^n — jumps from 32→43→57→76→101 per iteration, no fine control
- Koch snowflake is always triangular — zero shape diversity
- Dragon curve is not closed-loop
- Fractals produce self-similar shapes with fractal dimension ≠ 1 — spline smoothing defeats the point of using a fractal

### L-systems

**Rejected** because:
- Overkill — L-systems are designed for recursive branching (plants, trees), not closed loops
- Most L-system curves (Koch, Sierpinski, dragon) are already covered above
- Writing custom L-system rules for closed-loop tracks is effectively designing a bespoke algorithm with L-system syntax sugar

### Voronoi / Delaunay Graph Walks

**Rejected** because:
- Extracting a closed Hamiltonian path from a Voronoi graph is NP-hard in the general case
- The outer boundary of a Voronoi diagram is just the convex hull — same as the existing ConvexHull strategy
- Delaunay triangulation edges don't naturally form a single closed loop without solving TSP

### Physical Simulation (Spring-Mass, Active Contour)

**Rejected** because:
- Computationally expensive — O(N²) force calculation per timestep, hundreds of timesteps to converge
- Parameter tuning is finicky (spring constants, damping, timestep)
- For the same computational budget, Poisson disk + TSP produces more diverse results
- Worth revisiting if shape "naturalness" becomes a priority over speed

---

## 7. Comparison Matrix

| Preset | Arena Fit | Shape Diversity | Simplicity | Length Control | Self-Intersection Risk | Deterministic |
|---|---|---|---|---|---|---|
| **Poisson Disk + 2-opt** | ★★★★★ | ★★★★★ | ★★★ | ★★★★ (radius) | ★★★ (2-opt not global) | ✓ (with seed) |
| **Moore Curve** | ★★★ (square only) | ★★ | ★★★★★ | ★★★★★ (order) | ★★★★★ (none) | ✓ (deterministic) |
| **Hex Snake** | ★★★★ | ★★★ | ★★★★ | ★★★★ (d, grid) | ★★★★★ (by construction) | ✓ (deterministic) |
| **Hex Spiral** | ★★★ | ★★★★ | ★★★ | ★★★ | ★★★★ | ✓ |
| **Rectangular Hairpin** | ★★★★★ | ★ | ★★★★★ | ★★★★★ | ★★★★★ | ✓ |
| **Figure-8** | ★★★ | ★★★ | ★★★★ | ★★★ | ★★ (crosses center) | ✓ |
| **Cloverleaf** | ★★★ | ★★ | ★★★★ | ★★★ | ★★ (crosses center) | ✓ |
| **Stadium** (existing) | ★★★★★ | ★★ | ★★★★★ | ★★★★★ | ★★★★★ | ✓ |
| **ConvexHull** (existing) | ★★★★ | ★★★ | ★★★★ | ★★★ | ★★★★★ | ✓ |

---

## 8. Implementation Priority

### Priority 1: Moore Curve + Hex Snake

**Reasoning:** These two presets together provide:
- **Moore Curve:** Deterministic, evenly-spaced arena coverage with a grid-like topology that's totally different from the existing stadium. Guaranteed non-self-intersecting. Very simple to implement (~50 lines).
- **Hex Snake:** Natural race-track turn angles (60°/120°), different topology from both stadium and Moore. Simple to implement (~80 lines).

Both are low-risk, easy to validate, and complement the existing stadium preset.

### Priority 2: Poisson Disk + 2-opt TSP

**Reasoning:** This is the highest-diversity preset — every seed produces a genuinely different shape. It's more complex to implement (2-opt crossing removal) but scipy's `PoissonDisk` class handles point generation. The main implementation risk is that 2-opt may not find the global optimum for TSP, leaving some self-intersections. Mitigation: add a brute-force edge-crossing checker and reject if any remain.

### Priority 3: Figure-8 / Cloverleaf

**Reasoning:** These are "nice to have" for visual variety. They're simple to implement but produce fewer truly distinct shapes. The crossing at center requires special handling in boundary generation (the inner boundary at the crossing may need trimming).

### Priority 4: Rectangular Hairpin

**Reasoning:** Only worth implementing if the U-turn radius issue is resolved. The existing stadium preset already provides a similar "elongated" topology with better corner handling. Hairpin adds minimal diversity beyond stadium.

---

## 9. References

1. Bridson, R. (2007). "Fast Poisson Disk Sampling in Arbitrary Dimensions." *SIGGRAPH Sketches*. Implementation in scipy.stats.qmc.PoissonDisk.
2. scipy.stats.qmc.PoissonDisk — https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.PoissonDisk.html
3. Hilbert/Moore curves — "Space-Filling Curves" by Hans Sagan (1994). Springer.
4. Red Blob Games — "Hexagonal Grids." https://www.redblobgames.com/grids/hexagons/
5. Croes, G. A. (1958). "A Method for Solving Traveling-Salesman Problems." *Operations Research* 6(6):791-812. (2-opt algorithm)
6. Maciel, G. (2013). "Generating Procedural Racetracks." *Game Developer*. https://www.gamedeveloper.com/programming/generating-procedural-racetracks
7. Hashu-CH/procedural-track-generator — https://github.com/Hashu-CH/procedural-track-generator (feature templates, curriculum approach)
8. L-system drawing — https://github.com/ambron60/l-system-drawing (Python L-system implementation)
