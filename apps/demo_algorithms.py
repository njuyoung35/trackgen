"""Algorithm showcase — compare centerline and boundary generation methods.

Run: streamlit run apps/demo_algorithms.py
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from shapely.geometry import LineString, Polygon

from geometry.strategies import (
    BufferOffset,
    CloverleafGenerator,
    ConvexHullGenerator,
    FigureEightGenerator,
    HexSnakeGenerator,
    MooreCurveGenerator,
    NormalOffset,
    PoissonTSPGenerator,
    PolarGrowthGenerator,
    StadiumGenerator,
)

# ── sidebar: shared config ──────────────────────────────────────────

st.set_page_config(page_title="Algorithm Showcase", page_icon="🔬", layout="wide")
st.title("🔬  Track Generation — Algorithm Showcase")
st.caption("Compare different centerline and boundary algorithms side-by-side.")

with st.sidebar:
    st.header("🎛️ Shared Config")
    seed = st.number_input("Seed", value=42, min_value=0, max_value=9999, step=1, key="seed")
    target_len = st.slider("Target Length (m)", 40.0, 90.0, 60.0, 5.0)
    track_w = st.slider("Track Width (m)", 1.0, 4.0, 2.0, 0.1)
    wall_t = st.slider("Wall Thickness (m)", 0.1, 0.5, 0.25, 0.05)
    st.divider()
    st.caption("Change seed or sliders to re-generate all tabs.")

rng = np.random.default_rng(seed)


# ── helper: make a 2×2 figure ───────────────────────────────────────

def _make_fig(title: str) -> tuple:
    fig, axes = plt.subplots(2, 2, figsize=(14, 12))
    fig.suptitle(title, fontsize=14, fontweight="bold")
    return fig, axes


def _style_ax(ax, title: str) -> None:
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title(title)
    ax.grid(True, alpha=0.3)


# ── tabs ────────────────────────────────────────────────────────────

_T = st.tabs([
    "🏟️ Stadium",
    "🧭 Polar Growth",
    "🔺 Convex Hull",
    "🔲 Moore Curve",
    "⬡ Hex Snake",
    "🎲 Poisson TSP",
    "∞ Figure-8",
    "🍀 Cloverleaf",
    "🧱 Boundaries",
])

# ═══════════════════════════════════════════════════════════════════
# Tab 1: Stadium
# ═══════════════════════════════════════════════════════════════════

with _T[0]:
    st.markdown("""
    ### Stadium Shape
    
    Places waypoints on a **rounded rectangle** (stadium) inside the arena,
    perturbs them with Gaussian noise, and fits a periodic cubic spline.
    The shape is then uniformly scaled to hit the exact target length.
    
    **Strengths:** guaranteed arena fit, simple, fast.  
    **Weaknesses:** limited shape variety (always a rounded rectangle).
    """)

    c1, c2, c3 = st.columns(3)
    with c1:
        n_wp = st.slider("Waypoints", 12, 100, 48, 4, key="s_nwp")
    with c2:
        pert = st.slider("Perturbation (m)", 0.0, 2.0, 0.0, 0.1, key="s_pert")
    with c3:
        smooth = st.slider("Smoothing", 0.0, 100.0, 50.0, 5.0, key="s_smooth")

    gen = StadiumGenerator(num_waypoints=n_wp, perturbation_m=pert, smoothing=smooth)

    # Step 1: raw waypoints
    margin = 0.8
    w = rng.uniform(4.0, 6.0)
    max_h = 20.4 - w
    straight_h = rng.uniform(8.0, max_h)
    from geometry.strategies.stadium import _stadium_waypoints
    raw = _stadium_waypoints(w, straight_h, n_wp, margin)
    raw_c = np.vstack([raw, raw[:1]])

    # Step 2: perturbed
    noise = rng.normal(0, pert, size=raw.shape)
    pert_wp = raw + noise
    pert_wp[:, 0] = np.clip(pert_wp[:, 0], 0.0, 8.0)
    pert_wp[:, 1] = np.clip(pert_wp[:, 1], 0.0, 22.0)
    pert_wp_c = np.vstack([pert_wp, pert_wp[:1]])

    # Step 3: spline
    from geometry.strategies._common import fit_periodic_spline, scale_to_length
    n_pts = max(int(target_len / 0.25), 60)
    spline = fit_periodic_spline(pert_wp_c, n_pts, smooth)
    raw_len = float(np.sum(np.linalg.norm(np.diff(spline, axis=0), axis=1)))

    # Step 4: scaled
    cl = scale_to_length(spline.copy(), target_len)

    # Validation
    simple = LineString(cl).is_simple
    actual = float(np.sum(np.linalg.norm(np.diff(cl, axis=0), axis=1)))
    length_ok = abs(actual - target_len) / target_len < 0.02
    centered = cl - cl.mean(axis=0)
    arena_ok = (
        centered[:, 0].max() - centered[:, 0].min() <= 10.0
        and centered[:, 1].max() - centered[:, 1].min() <= 26.0
    )

    fig, axes = _make_fig(f"Stadium — {n_wp} wp, σ={pert:.1f}, s={smooth:.0f}")
    _style_ax(axes[0, 0], f"1. Raw Waypoints ({len(raw)} pts)")
    axes[0, 0].plot(raw_c[:, 0], raw_c[:, 1], "bo-", ms=3, lw=0.8)

    _style_ax(axes[0, 1], "2. Perturbed")
    axes[0, 1].plot(raw_c[:, 0], raw_c[:, 1], "bo-", ms=2, lw=0.3, alpha=0.3)
    axes[0, 1].plot(pert_wp_c[:, 0], pert_wp_c[:, 1], "ro-", ms=3, lw=0.8)

    _style_ax(axes[1, 0], f"3. Spline ({raw_len:.1f} m)")
    axes[1, 0].plot(pert_wp_c[:, 0], pert_wp_c[:, 1], "ro", ms=3, alpha=0.4)
    axes[1, 0].plot(spline[:, 0], spline[:, 1], "b-", lw=1.5)

    _style_ax(axes[1, 1], f"4. Scaled to {target_len:.0f} m")
    axes[1, 1].plot(spline[:, 0], spline[:, 1], "b-", lw=1, alpha=0.3)
    axes[1, 1].plot(cl[:, 0], cl[:, 1], "r-", lw=2)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    c1, c2, c3 = st.columns(3)
    c1.metric("Simple", "✅" if simple else "❌")
    c2.metric("Length ±2%", "✅" if length_ok else "❌", f"{actual:.1f} m")
    c3.metric("Arena", "✅" if arena_ok else "❌")

# ═══════════════════════════════════════════════════════════════════
# Tab 2: Polar Growth
# ═══════════════════════════════════════════════════════════════════

with _T[1]:
    st.markdown("""
    ### Polar Growth
    
    An **angle-based random walk** from the origin. At each step, the heading
    changes by at most `max_curvature × step_size`. When ~70% of the target
    length is reached, a **cubic Bezier curve** closes the loop back to origin
    with C² continuity. A periodic spline smooths the result.
    
    **Strengths:** organic, flowing shapes; direct curvature control.  
    **Weaknesses:** may self-intersect or exceed arena bounds (rejection sampling).
    """)

    c1, c2, c3 = st.columns(3)
    with c1:
        kappa = st.slider("Max Curvature (rad/m)", 0.5, 8.0, 2.0, 0.5, key="p_kappa")
    with c2:
        p_step = st.slider("Step Size (m)", 0.1, 1.0, 0.25, 0.05, key="p_step")
    with c3:
        p_smooth = st.slider("Smoothing", 0.0, 50.0, 10.0, 5.0, key="p_smooth")

    pgen = PolarGrowthGenerator(max_curvature=kappa, step_size_m=p_step, smoothing=p_smooth)

    # Replicate walk logic for visualization
    step = p_step
    closure_ratio = 0.3
    points = [(0.0, 0.0)]
    x, y, theta = 0.0, 0.0, 0.0
    cum_len = 0.0
    walk_target = target_len * (1.0 - closure_ratio)
    while cum_len < walk_target:
        dtheta = rng.uniform(-kappa * step, kappa * step)
        theta += dtheta
        x += step * np.cos(theta)
        y += step * np.sin(theta)
        points.append((x, y))
        cum_len += step

    walk_pts = np.array(points)
    # Bezier closure
    p0 = walk_pts[-1]
    p3 = np.array([0.0, 0.0])
    t0 = np.array([np.cos(theta), np.sin(theta)])
    t3 = np.array([1.0, 0.0])
    chord = np.linalg.norm(p3 - p0)
    d = max(chord / 3.0, step)
    p1 = p0 + t0 * d
    p2 = p3 - t3 * d
    n_bez = max(int(chord / step), 5)
    tv = np.linspace(0, 1, n_bez)[:, None]
    bez = ((1-tv)**3*p0 + 3*(1-tv)**2*tv*p1 + 3*(1-tv)*tv**2*p2 + tv**3*p3)
    all_pts_list = list(points)
    all_pts_list.extend((float(b[0]), float(b[1])) for b in bez[1:])
    all_pts = np.array(all_pts_list)

    keep = np.ones(len(all_pts), dtype=bool)
    keep[1:] = np.any(np.diff(all_pts, axis=0) != 0, axis=1)
    all_pts = all_pts[keep]

    n_pts = max(int(target_len / 0.25), 60)
    p_spline = fit_periodic_spline(all_pts, n_pts, p_smooth) if len(all_pts) >= 4 else all_pts
    p_raw_len = float(np.sum(np.linalg.norm(np.diff(p_spline, axis=0), axis=1)))
    p_cl = scale_to_length(p_spline.copy(), target_len)

    p_simple = LineString(p_cl).is_simple

    fig, axes = _make_fig(f"Polar Growth — κ={kappa}, step={p_step}, s={p_smooth}")
    _style_ax(axes[0, 0], f"1. Walk ({len(points)} steps)")
    axes[0, 0].plot(walk_pts[:, 0], walk_pts[:, 1], "b-", lw=0.8)
    axes[0, 0].plot(0, 0, "go", ms=8)

    _style_ax(axes[0, 1], "2. Bezier Closure")
    axes[0, 1].plot(all_pts[:, 0], all_pts[:, 1], "b-", lw=0.8)
    axes[0, 1].plot(walk_pts[-1, 0], walk_pts[-1, 1], "ro", ms=6, label="Walk end")
    axes[0, 1].plot(0, 0, "go", ms=8, label="Origin")
    axes[0, 1].legend(fontsize=8)

    _style_ax(axes[1, 0], f"3. Spline ({p_raw_len:.1f} m)")
    axes[1, 0].plot(all_pts[:, 0], all_pts[:, 1], "ro", ms=2, alpha=0.4)
    axes[1, 0].plot(p_spline[:, 0], p_spline[:, 1], "b-", lw=1.5)

    _style_ax(axes[1, 1], f"4. Scaled to {target_len:.0f} m")
    axes[1, 1].plot(p_spline[:, 0], p_spline[:, 1], "b-", lw=1, alpha=0.3)
    axes[1, 1].plot(p_cl[:, 0], p_cl[:, 1], "r-", lw=2)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.metric("Simple (non-self-intersecting)", "✅" if p_simple else "❌")
    if not p_simple:
        st.info("💡 Self-intersection is common at this density. Try shorter length or lower curvature.")

# ═══════════════════════════════════════════════════════════════════
# Tab 3: Convex Hull
# ═══════════════════════════════════════════════════════════════════

with _T[2]:
    st.markdown("""
    ### Convex Hull
    
    Places random points in the arena, computes their **convex hull**, then
    displaces the midpoint of each hull edge inward/outward for an organic shape.
    A periodic spline smooths the result.
    
    **Strengths:** guaranteed convex-ish, simple, reasonably fast.  
    **Weaknesses:** no direct length control (relies on post-hoc scaling);
    limited shape diversity (always convex-ish).
    """)

    c1, c2, c3 = st.columns(3)
    with c1:
        h_n = st.slider("Random Points", 8, 50, 20, 2, key="h_n")
    with c2:
        h_pert = st.slider("Midpoint Disp. (m)", 0.0, 3.0, 1.0, 0.1, key="h_pert")
    with c3:
        h_smooth = st.slider("Smoothing", 0.0, 30.0, 5.0, 1.0, key="h_smooth")

    hgen = ConvexHullGenerator(num_points=h_n, perturbation_m=h_pert, smoothing=h_smooth)
    h_cl = hgen.generate(target_len, rng)

    # Visualize steps
    margin = 0.8
    aw = 8.0 - 2 * margin
    ah = 22.0 - 2 * margin
    pts_x = rng.uniform(margin, margin + aw, h_n)
    pts_y = rng.uniform(margin, margin + ah, h_n)
    rnd_pts = np.column_stack([pts_x, pts_y])

    from scipy.spatial import ConvexHull
    hull = ConvexHull(rnd_pts)
    hull_pts = rnd_pts[hull.vertices]

    h_waypoints = []
    n_hull = len(hull_pts)
    for i in range(n_hull):
        h_waypoints.append((float(hull_pts[i, 0]), float(hull_pts[i, 1])))
        j = (i + 1) % n_hull
        mid = (hull_pts[i] + hull_pts[j]) / 2.0
        disp = rng.normal(0, h_pert, 2)
        mid += disp
        mid[0] = np.clip(mid[0], margin, margin + aw)
        mid[1] = np.clip(mid[1], margin, margin + ah)
        h_waypoints.append((float(mid[0]), float(mid[1])))
    h_wp_arr = np.array(h_waypoints)
    h_wp_c = np.vstack([h_wp_arr, h_wp_arr[:1]])

    n_pts = max(int(target_len / 0.25), 60)
    h_spline = fit_periodic_spline(h_wp_c, n_pts, h_smooth)
    h_raw_len = float(np.sum(np.linalg.norm(np.diff(h_spline, axis=0), axis=1)))

    h_simple = LineString(h_cl).is_simple

    fig, axes = _make_fig(f"Convex Hull — {h_n} pts, σ={h_pert:.1f}, s={h_smooth:.0f}")
    _style_ax(axes[0, 0], "1. Random Points + Hull")
    axes[0, 0].scatter(rnd_pts[:, 0], rnd_pts[:, 1], c="gray", s=10, alpha=0.5)
    for i in range(n_hull):
        j = (i + 1) % n_hull
        axes[0, 0].plot([hull_pts[i, 0], hull_pts[j, 0]],
                        [hull_pts[i, 1], hull_pts[j, 1]], "b-", lw=1.5)
    axes[0, 0].scatter(hull_pts[:, 0], hull_pts[:, 1], c="blue", s=30)

    _style_ax(axes[0, 1], "2. Midpoint Displacement")
    axes[0, 1].plot(h_wp_c[:, 0], h_wp_c[:, 1], "ro-", ms=3, lw=0.8)

    _style_ax(axes[1, 0], f"3. Spline ({h_raw_len:.1f} m)")
    axes[1, 0].plot(h_wp_c[:, 0], h_wp_c[:, 1], "ro", ms=2, alpha=0.3)
    axes[1, 0].plot(h_spline[:, 0], h_spline[:, 1], "b-", lw=1.5)

    _style_ax(axes[1, 1], f"4. Scaled to {target_len:.0f} m")
    axes[1, 1].plot(h_spline[:, 0], h_spline[:, 1], "b-", lw=1, alpha=0.3)
    axes[1, 1].plot(h_cl[:, 0], h_cl[:, 1], "r-", lw=2)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.metric("Simple", "✅" if h_simple else "❌")


# ═══════════════════════════════════════════════════════════════════
# Tab 4: Moore Curve
# ═══════════════════════════════════════════════════════════════════

with _T[3]:
    st.markdown("""
    ### Moore Curve (Closed Hilbert)

    A **space-filling curve** variant that forms a natural closed loop.
    At order 3, it produces 64 cells in an 8×8 grid — ideal for 60–90 m
    tracks after scaling.  The curve visits every cell exactly once in a
    self-avoiding pattern then returns to start.

    **Strengths:** deterministic, guaranteed non-self-intersecting, excellent
    arena coverage.  **Weaknesses:** grid-like topology, right-angle turns
    need aggressive spline smoothing.
    """)

    c1, c2 = st.columns(2)
    with c1:
        m_order = st.slider("Order", 2, 4, 3, 1, key="m_order")
    with c2:
        m_pert = st.slider("Perturbation (m)", 0.0, 0.5, 0.15, 0.05, key="m_pert")

    mgen = MooreCurveGenerator(order=m_order, perturbation_m=m_pert, smoothing=10.0)
    m_cl = mgen.generate(target_len, rng)

    # Visualize raw Moore waypoints
    from geometry.strategies.moore_curve import _hilbert_xy
    grid = 1 << m_order
    cell = 6.4 / grid
    y_off = 0.8 + (20.4 - grid * cell) / 2
    n_cells = 1 << (2 * m_order)
    raw_moore = []
    for i in range(n_cells):
        gx, gy = _hilbert_xy(m_order, i)
        raw_moore.append((0.8 + gx * cell + cell/2, y_off + gy * cell + cell/2))
    raw_moore = np.array(raw_moore)

    m_simple = LineString(m_cl).is_simple

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10))
    _style_ax(ax1, f"Moore Curve (order {m_order}, {len(raw_moore)} cells)")
    ax1.plot(raw_moore[:, 0], raw_moore[:, 1], "bo-", ms=3, lw=0.8)
    ax1.plot(raw_moore[-1, 0], raw_moore[-1, 1], "ro", ms=6)
    ax1.plot(raw_moore[0, 0], raw_moore[0, 1], "go", ms=8)

    _style_ax(ax2, f"Spline + Scaled ({m_cl.shape[0]} pts)")
    ax2.plot(raw_moore[:, 0], raw_moore[:, 1], "bo", ms=2, alpha=0.3)
    ax2.plot(m_cl[:, 0], m_cl[:, 1], "r-", lw=2)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.metric("Simple", "✅" if m_simple else "❌")

# ═══════════════════════════════════════════════════════════════════
# Tab 5: Hex Snake
# ═══════════════════════════════════════════════════════════════════

with _T[4]:
    st.markdown("""
    ### Hexagonal Grid Snake

    Points placed on a **hexagonal lattice** and connected in a snake
    (zigzag) pattern across the arena.  Natural 60°/120° turn angles
    suit race track geometry.

    **Strengths:** natural turn angles, simple construction, good arena
    coverage.  **Weaknesses:** U-turns at row ends can be tight.
    """)

    c1, c2 = st.columns(2)
    with c1:
        h_spacing = st.slider("Hex Spacing (m)", 1.0, 3.0, 2.0, 0.1, key="hsp_spacing")
    with c2:
        hsp_pert = st.slider("Perturbation (m)", 0.0, 0.5, 0.2, 0.05, key="hsp_pert")

    hgen = HexSnakeGenerator(spacing_m=h_spacing, perturbation_m=hsp_pert, smoothing=10.0)
    hsp_cl = hgen.generate(target_len, rng)

    # Raw hex grid
    d = h_spacing
    col_sp = d * np.sqrt(3) / 2
    margin = 0.8
    arena_w = 8.0 - 2 * margin
    arena_h = 22.0 - 2 * margin
    nc = max(2, int((arena_w - d) / col_sp) + 1)
    nr = max(2, int((arena_h - d) / d) + 1)
    x_off = margin + (arena_w - (nc - 1) * col_sp) / 2
    y_off = margin + (arena_h - (nr - 1) * d) / 2
    raw_hex = []
    for row in range(nr):
        cols = range(nc) if row % 2 == 0 else range(nc - 1, -1, -1)
        for col in cols:
            x = x_off + col * col_sp
            y = y_off + row * d
            if col % 2 == 1:
                y += d / 2
            raw_hex.append((x, y))
    raw_hex = np.array(raw_hex)

    hsp_simple = LineString(hsp_cl).is_simple

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10))
    _style_ax(ax1, f"Hex Grid ({nr}×{nc}, snake order)")
    ax1.plot(raw_hex[:, 0], raw_hex[:, 1], "o-", ms=4, lw=0.8, color="orange")
    ax1.plot(raw_hex[0, 0], raw_hex[0, 1], "go", ms=8)

    _style_ax(ax2, f"Spline + Scaled ({hsp_cl.shape[0]} pts)")
    ax2.plot(raw_hex[:, 0], raw_hex[:, 1], "o", ms=2, alpha=0.3, color="orange")
    ax2.plot(hsp_cl[:, 0], hsp_cl[:, 1], "r-", lw=2)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.metric("Simple", "✅" if hsp_simple else "❌")

# ═══════════════════════════════════════════════════════════════════
# Tab 6: Poisson TSP
# ═══════════════════════════════════════════════════════════════════

with _T[5]:
    st.markdown("""
    ### Poisson Disk + 2-opt TSP

    **Poisson disk sampling** places well-spaced random points, then a
    **greedy nearest-neighbor TSP** tour orders them into a closed loop.
    **2-opt** crossing removal cleans up remaining intersections.

    **Strengths:** maximum shape diversity — every seed is unique.
    **Weaknesses:** 2-opt is local, some crossings may remain.
    """)

    c1, c2 = st.columns(2)
    with c1:
        p_radius = st.slider("Min Separation (m)", 1.0, 3.0, 2.0, 0.1, key="pt_radius")
    with c2:
        pt_pert = st.slider("Perturbation (m)", 0.0, 0.5, 0.2, 0.05, key="pt_pert")

    pgen = PoissonTSPGenerator(radius_m=p_radius, perturbation_m=pt_pert, smoothing=5.0)
    p_cl = pgen.generate(target_len, rng)

    # Raw points visualization
    from geometry.strategies.poisson_tsp import _poisson_disk, _greedy_tour
    raw_pts = _poisson_disk(margin, margin, margin + arena_w, margin + arena_h, p_radius, rng)
    if len(raw_pts) >= 4:
        from scipy.spatial.distance import cdist
        dmat = cdist(raw_pts, raw_pts)
        tour = _greedy_tour(dmat)
        ordered = raw_pts[tour]
    else:
        ordered = raw_pts

    p_simple = LineString(p_cl).is_simple

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10))
    _style_ax(ax1, f"Poisson Disk ({len(raw_pts)} pts) + TSP Tour")
    if len(ordered) > 1:
        ax1.plot(ordered[:, 0], ordered[:, 1], "o-", ms=4, lw=0.8, color="purple")
    ax1.scatter(raw_pts[:, 0], raw_pts[:, 1], c="purple", s=15, alpha=0.5)

    _style_ax(ax2, f"Spline + Scaled ({p_cl.shape[0]} pts)")
    if len(ordered) > 1:
        ax2.plot(ordered[:, 0], ordered[:, 1], "o", ms=2, alpha=0.3, color="purple")
    ax2.plot(p_cl[:, 0], p_cl[:, 1], "r-", lw=2)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.metric("Simple", "✅" if p_simple else "❌")

# ═══════════════════════════════════════════════════════════════════
# Tab 7: Figure-8
# ═══════════════════════════════════════════════════════════════════

with _T[6]:
    st.markdown("""
    ### Figure-8 (Lemniscate)

    Parametric lemniscate stretched to fit the arena aspect ratio.
    The figure-8 naturally crosses at center — the spline smooths
    the crossing into a valid single loop.

    **Strengths:** classic racing topology, simple parametric equation.
    **Weaknesses:** limited shape variety, crosses at center.
    """)

    c1, c2, c3 = st.columns(3)
    with c1:
        f_amp = st.slider("Amplitude (m)", 2.0, 5.0, 3.5, 0.1, key="f_amp")
    with c2:
        f_str = st.slider("Stretch", 2.0, 5.0, 3.0, 0.1, key="f_str")
    with c3:
        f_pert = st.slider("Perturbation (m)", 0.0, 0.5, 0.3, 0.05, key="f_pert")

    fgen = FigureEightGenerator(amplitude=f_amp, stretch=f_str, perturbation_m=f_pert)
    f_cl = fgen.generate(target_len, rng)

    f_simple = LineString(f_cl).is_simple

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10))
    t_param = np.linspace(0, 2*np.pi, 200)
    raw_x = f_amp * np.cos(t_param) + 4.0
    raw_y = f_amp * f_str * np.sin(t_param) * np.cos(t_param) + 11.0

    _style_ax(ax1, "Raw Lemniscate")
    ax1.plot(raw_x, raw_y, "b-", lw=1)

    _style_ax(ax2, f"Perturbed + Scaled ({f_cl.shape[0]} pts)")
    ax2.plot(raw_x, raw_y, "b-", lw=0.5, alpha=0.3)
    ax2.plot(f_cl[:, 0], f_cl[:, 1], "r-", lw=2)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.metric("Simple", "✅" if f_simple else "❌")

# ═══════════════════════════════════════════════════════════════════
# Tab 8: Cloverleaf
# ═══════════════════════════════════════════════════════════════════

with _T[7]:
    st.markdown("""
    ### Cloverleaf (Rose Curve)

    Four-lobed **rose curve** (r = R·|cos(2θ)|) produces a cloverleaf
    topology.  Each lobe forms a natural turn — classic for racing circuits.

    **Strengths:** distinctive visual, simple parametric equation.
    **Weaknesses:** all cloverleaves look similar, crosses at center.
    """)

    c1, c2 = st.columns(2)
    with c1:
        c_rad = st.slider("Radius (m)", 3.0, 7.0, 5.0, 0.1, key="c_rad")
    with c2:
        c_pert = st.slider("Perturbation (m)", 0.0, 0.5, 0.3, 0.05, key="c_pert")

    cgen = CloverleafGenerator(radius_m=c_rad, perturbation_m=c_pert)
    c_cl = cgen.generate(target_len, rng)

    c_simple = LineString(c_cl).is_simple

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10))
    t_param = np.linspace(0, 2*np.pi, 200)
    r_t = c_rad * np.abs(np.cos(2 * t_param))
    raw_x = r_t * np.cos(t_param) + 4.0
    raw_y = r_t * np.sin(t_param) + 11.0

    _style_ax(ax1, "Raw Cloverleaf")
    ax1.plot(raw_x, raw_y, "g-", lw=1)

    _style_ax(ax2, f"Perturbed + Scaled ({c_cl.shape[0]} pts)")
    ax2.plot(raw_x, raw_y, "g-", lw=0.5, alpha=0.3)
    ax2.plot(c_cl[:, 0], c_cl[:, 1], "r-", lw=2)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.metric("Simple", "✅" if c_simple else "❌")
# ═══════════════════════════════════════════════════════════════════
# Tab 9: Boundaries
# ═══════════════════════════════════════════════════════════════════

with _T[8]:
    st.markdown("""
    ### Boundary Generation
    
    Two approaches applied to the **same centerline** (from the Stadium generator):
    
    - **Shapely Buffer:** converts centerline → Polygon → `buffer(±half_extent)`.
      Robust, handles self-intersections automatically.
    - **Normal Offset:** computes tangent/normal at each point, offsets by
      `±half_extent`. Simpler to understand, but sharp corners need fillet arcs.
    """)

    # Generate a shared centerline
    sgen = StadiumGenerator(num_waypoints=48, perturbation_m=0.0, smoothing=50.0)
    b_cl = sgen.generate(target_len, rng)

    c1, c2 = st.columns(2)
    with c1:
        b_join = st.selectbox("Normal Offset Join", ["round", "miter"], key="b_join")

    bo = BufferOffset()
    no = NormalOffset(join_style=b_join)

    b_outer, b_inner, _, _ = bo.generate(b_cl, track_w, wall_t)
    n_outer, n_inner, _, _ = no.generate(b_cl, track_w, wall_t)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 12))

    for ax, outer, inner, title in [
        (ax1, b_outer, b_inner, "Shapely Buffer"),
        (ax2, n_outer, n_inner, f"Normal Offset ({b_join})"),
    ]:
        if len(outer) > 0:
            ax.fill(outer[:, 0], outer[:, 1], facecolor="lightgray",
                    edgecolor="gray", lw=0.8, alpha=0.3)
        if len(inner) > 0:
            ax.fill(inner[:, 0], inner[:, 1], facecolor="white",
                    edgecolor="gray", lw=0.8)
        ax.plot(b_cl[:, 0], b_cl[:, 1], "b-", lw=1.5, label="Centerline")
        ax.plot(b_cl[0, 0], b_cl[0, 1], "go", ms=8, label="Start")
        _style_ax(ax, title)
        ax.legend(fontsize=8)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # Diff metrics
    if len(b_inner) > 0 and len(n_inner) > 0:
        b_area = Polygon(b_outer).area - Polygon(b_inner).area if len(b_inner) > 0 else 0
        n_area = Polygon(n_outer).area - Polygon(n_inner).area if len(n_inner) > 0 else 0
        c1, c2 = st.columns(2)
        c1.metric("Buffer Track Area", f"{b_area:.1f} m²")
        c2.metric("Normal Offset Track Area", f"{n_area:.1f} m²")
