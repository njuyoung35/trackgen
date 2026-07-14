"""Educational demo — visualize each step of track geometry generation.

Run: streamlit run apps/demo_geometry.py
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from scipy.interpolate import splev, splprep
from shapely.geometry import LineString, MultiPolygon, Polygon

from geometry.strategies.stadium import _stadium_waypoints

# ── sidebar ─────────────────────────────────────────────────────────

st.set_page_config(page_title="Track Geometry Demo", page_icon="🛤️", layout="wide")
st.title("🛤️  Track Geometry — Step-by-Step Demo")
st.caption("Understand how centerlines and boundaries are generated.")

with st.sidebar:
    st.header("🎛️ Parameters")
    seed = st.number_input("Seed", value=42, min_value=0, step=1, key="seed")
    target_len = st.slider("Target Length (m)", 40.0, 90.0, 60.0, 5.0, key="len")
    track_w = st.slider("Track Width (m)", 1.0, 4.0, 2.0, 0.1, key="tw")
    wall_t = st.slider("Wall Thickness (m)", 0.1, 0.5, 0.25, 0.05, key="wt")
    n_wp = st.slider("Waypoints", 12, 100, 48, 4, key="nwp")
    pert = st.slider("Perturbation (m)", 0.0, 2.0, 0.0, 0.1, key="pert")
    smooth = st.slider("Smoothing", 0.0, 100.0, 50.0, 5.0, key="smooth")
    st.divider()
    st.caption("Stadium dimensions (random per seed):")
    st_div_w = st.empty()
    st_div_h = st.empty()

# ── generate all stages ─────────────────────────────────────────────

rng = np.random.default_rng(seed)
margin = 0.8

# Stage 0: pick random stadium dimensions
w = rng.uniform(4.0, 6.0)
max_h = 20.4 - w
straight_h = rng.uniform(8.0, max_h)
st_div_w.metric("Stadium Width", f"{w:.1f} m")
st_div_h.metric("Straight Height", f"{straight_h:.1f} m")

# Stage 1: raw waypoints
raw_wp = _stadium_waypoints(w, straight_h, n_wp, margin)
raw_wp_closed = np.vstack([raw_wp, raw_wp[:1]])

# Stage 2: perturbed waypoints
noise = rng.normal(0, pert, size=raw_wp.shape)
pert_wp = raw_wp + noise
pert_wp[:, 0] = np.clip(pert_wp[:, 0], 0.0, 8.0)
pert_wp[:, 1] = np.clip(pert_wp[:, 1], 0.0, 22.0)
pert_wp_closed = np.vstack([pert_wp, pert_wp[:1]])

# Stage 3: spline fit
n_pts = max(int(target_len / 0.25), 60)
try:
    tck, _ = splprep(
        [pert_wp_closed[:, 0], pert_wp_closed[:, 1]],
        s=smooth, per=1, k=3,
    )
    u = np.linspace(0, 1, n_pts)
    spline = np.column_stack(splev(u, tck))
except Exception:
    from geometry.strategies._common import _resample_polyline
    spline = _resample_polyline(pert_wp_closed, n_pts)
spline[-1] = spline[0]
raw_len = float(np.sum(np.linalg.norm(np.diff(spline, axis=0), axis=1)))

# Stage 4: scaled to target length
if raw_len > 0:
    ratio = target_len / raw_len
    centroid = spline.mean(axis=0)
    scaled = (spline - centroid) * ratio + centroid
else:
    scaled = spline
scaled[-1] = scaled[0]

# Stage 5: boundaries via Shapely buffer
half_ext = track_w / 2.0 + wall_t
ls = LineString(scaled)
poly = Polygon(ls) if ls.is_ring else Polygon(scaled)


def _largest_polygon(geom):
    """Return the largest Polygon from a Polygon or MultiPolygon."""
    if isinstance(geom, MultiPolygon):
        return max(geom.geoms, key=lambda p: p.area)
    return geom
outer_raw = poly.buffer(half_ext)
outer = np.array(_largest_polygon(outer_raw).exterior.coords)
inner_raw = poly.buffer(-half_ext)
inner = (
    np.array(_largest_polygon(inner_raw).exterior.coords)
    if not inner_raw.is_empty
    else np.zeros((0, 2))
)

# Stage 6: validation
checks = {}
checks["Closed"] = np.linalg.norm(scaled[0] - scaled[-1]) < 0.01
checks["Simple"] = LineString(scaled).is_simple
actual_len = float(np.sum(np.linalg.norm(np.diff(scaled, axis=0), axis=1)))
checks["Length ±2%"] = abs(actual_len - target_len) / target_len < 0.02
centered = scaled - scaled.mean(axis=0)
checks["Arena (10×26 m)"] = (
    centered[:, 0].max() - centered[:, 0].min() <= 10.0
    and centered[:, 1].max() - centered[:, 1].min() <= 26.0
)
checks["Inner wall OK"] = len(inner) > 0

# ── tabs ────────────────────────────────────────────────────────────

t1, t2, t3, t4, t5 = st.tabs([
    "🏗️ Waypoints",
    "📐 Spline Fit",
    "📏 Scale to Length",
    "🧱 Boundaries",
    "✅ Validation",
])

# ── Tab 1: Waypoints ────────────────────────────────────────────────

with t1:
    st.markdown("""
    ### Stadium Waypoints
    
    A **stadium shape** (rounded rectangle) is placed inside the
    8 m × 22 m Roboracer arena.  Waypoints are evenly spaced along
    its perimeter — two straight segments connected by semicircular ends.
    
    The width and height are randomized per seed to produce variety.
    Perturbation adds Gaussian jitter to break up the perfectly smooth shape.
    """)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 12))

    # Left: raw stadium
    ax1.plot(raw_wp_closed[:, 0], raw_wp_closed[:, 1], "bo-", ms=4, lw=1, label="Raw waypoints")
    ax1.plot(raw_wp_closed[0, 0], raw_wp_closed[0, 1], "go", ms=8, label="Start")
    ax1.set_xlim(0, 8)
    ax1.set_ylim(0, 22)
    ax1.set_aspect("equal")
    ax1.set_xlabel("x [m]")
    ax1.set_ylabel("y [m]")
    ax1.set_title(f"Raw Stadium — {n_wp} waypoints")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Right: perturbed
    ax2.plot(raw_wp_closed[:, 0], raw_wp_closed[:, 1], "bo-", ms=3, lw=0.5, alpha=0.3, label="Raw")
    ax2.plot(pert_wp_closed[:, 0], pert_wp_closed[:, 1], "ro-", ms=4, lw=1, label="Perturbed")
    ax2.plot(pert_wp_closed[0, 0], pert_wp_closed[0, 1], "go", ms=8)
    ax2.set_xlim(0, 8)
    ax2.set_ylim(0, 22)
    ax2.set_aspect("equal")
    ax2.set_xlabel("x [m]")
    ax2.set_ylabel("y [m]")
    ax2.set_title(f"Perturbed — σ = {pert:.1f} m")
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

# ── Tab 2: Spline Fit ───────────────────────────────────────────────

with t2:
    st.markdown(f"""
    ### Periodic Cubic Spline
    
    `scipy.interpolate.splprep` fits a **periodic cubic B-spline** through
    the perturbed waypoints.  The `per=1` flag ensures the curve closes
    smoothly (C² continuity at the start/end seam).
    
    Smoothing factor `s = {smooth:.0f}` controls how closely the spline
    follows the waypoints.  Higher values produce a looser, smoother fit.
    """)

    fig, ax = plt.subplots(figsize=(10, 12))
    ax.plot(pert_wp_closed[:, 0], pert_wp_closed[:, 1], "ro", ms=5, alpha=0.5, label="Waypoints")
    ax.plot(spline[:, 0], spline[:, 1], "b-", lw=2, label="Spline")
    ax.plot(spline[0, 0], spline[0, 1], "go", ms=8, label="Start")
    ax.set_xlim(
        max(0, spline[:, 0].min() - 2), min(10, spline[:, 0].max() + 2),
    )
    ax.set_ylim(
        max(0, spline[:, 1].min() - 2), min(26, spline[:, 1].max() + 2),
    )
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title(f"Spline — {n_pts} points, length = {raw_len:.1f} m")
    ax.legend()
    ax.grid(True, alpha=0.3)
    st.pyplot(fig)
    plt.close(fig)

# ── Tab 3: Scale to Length ──────────────────────────────────────────

with t3:
    st.markdown(f"""
    ### Uniform Scaling
    
    The spline's natural length is **{raw_len:.1f} m** — shorter than
    the target **{target_len:.0f} m**.  The entire curve is scaled
    uniformly about its centroid by a factor of **{ratio:.3f}×**.
    
    This preserves the shape while hitting the exact target length.
    A ratio close to 1.0 means the stadium dimensions were well-chosen.
    """)

    fig, ax = plt.subplots(figsize=(10, 12))
    ax.plot(spline[:, 0], spline[:, 1], "b-", lw=1.5, alpha=0.4, label=f"Before ({raw_len:.1f} m)")
    ax.plot(scaled[:, 0], scaled[:, 1], "r-", lw=2, label=f"After ({target_len:.0f} m)")
    ax.plot(scaled[0, 0], scaled[0, 1], "go", ms=8, label="Start")
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title(f"Scale: ×{ratio:.3f}  |  {raw_len:.1f} m → {target_len:.0f} m")
    ax.legend()
    ax.grid(True, alpha=0.3)
    st.pyplot(fig)
    plt.close(fig)

# ── Tab 4: Boundaries ───────────────────────────────────────────────

with t4:
    st.markdown(f"""
    ### Shapely Buffer Boundaries
    
    The centerline is converted to a `shapely.Polygon`, then buffered
    outward and inward by `±({track_w:.1f}/2 + {wall_t:.2f}) = ±{half_ext:.2f} m`.
    
    - **Outer wall** = polygon + half_ext (positive buffer)
    - **Inner wall** = polygon − half_ext (negative buffer)
    
    If the inner buffer collapses (track too narrow at some point),
    the centerline is rejected and regeneration is attempted.
    """)

    fig, ax = plt.subplots(figsize=(10, 14))
    if len(outer) > 0:
        ax.fill(outer[:, 0], outer[:, 1], facecolor="lightgray", edgecolor="gray", lw=1, alpha=0.3)
    if len(inner) > 0:
        ax.fill(inner[:, 0], inner[:, 1], facecolor="white", edgecolor="gray", lw=1)
    ax.plot(scaled[:, 0], scaled[:, 1], "b-", lw=1.5, label="Centerline")
    ax.plot(scaled[0, 0], scaled[0, 1], "go", ms=8, label="Start")
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title(f"Boundaries — track width {track_w:.1f} m, wall {wall_t:.2f} m")
    ax.legend(loc="upper right")
    ax.grid(True, alpha=0.3)
    st.pyplot(fig)
    plt.close(fig)

# ── Tab 5: Validation ───────────────────────────────────────────────

with t5:
    st.markdown("""
    ### Validation Checks
    
    Each generated track must pass all checks.  If any check fails,
    the pipeline discards the track and tries again with a new seed
    (**rejection sampling**).
    """)

    all_pass = all(checks.values())
    cols = st.columns(len(checks))
    for i, (name, ok) in enumerate(checks.items()):
        with cols[i]:
            if ok:
                st.success(f"✅ {name}")
            else:
                st.error(f"❌ {name}")

    st.divider()

    if all_pass:
        st.success("🎉 All checks passed — track is valid!")
        st.metric("Actual Length", f"{actual_len:.1f} m",
                  f"{(actual_len - target_len):+.1f} m vs target")
        st.metric("Scale Ratio", f"{ratio:.3f}×",
                  "Closer to 1.0 = better" if 0.9 < ratio < 1.3 else "Far from 1.0 — try different params")
    else:
        st.error("❌ Some checks failed.  Try different parameters or click Regenerate.")
        st.info("💡 Tip: shorter target length, wider track, or more smoothing helps.")

    st.caption(f"Seed: {seed}  |  Stadium: {w:.1f}×{straight_h:.1f} m  |  Raw length: {raw_len:.1f} m")
