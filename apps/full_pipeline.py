"""Streamlit UI for the Roboracer track generation pipeline.

Config → Geometry → Export → INI → Raceline Optimization
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from distparser import DistGraph, ParseError, UnknownDistributionError, parse_dist

from config import PipelineConfig, export_config, load_config, make_default
from export import export_track
from geometry import PolarGrowth, TrackGeometry, generate_track
from ini import generate_ini
from raceline import run_raceline

# ── session state keys ──────────────────────────────────────────────
_K = {
    "config": "config",
    "dist_strings": "dist_strings",
    "loaded_file": "loaded_file",
    "geometry": "geometry",
    "ini_path": "ini_path",
    "raceline_csv": "raceline_csv",
    "opt_centerline": "opt_centerline",
}


# ── init ────────────────────────────────────────────────────────────

def _init() -> None:
    if _K["config"] not in st.session_state:
        cfg = load_config(cli_args={
            "seed": 42,
            "track_length_m": 60.0,
            "min_drivable_width_m": 2.0,
            "safety_margin_m": 0.4,
        })
        st.session_state[_K["config"]] = cfg
        st.session_state[_K["dist_strings"]] = _extract_display(cfg)
        st.session_state[_K["loaded_file"]] = None


def _extract_display(cfg: PipelineConfig) -> dict[str, str]:
    result: dict[str, str] = {}
    for f in PipelineConfig.DIST_FIELDS:
        expr = cfg._dist_expressions.get(f)
        result[f] = expr if expr is not None else str(getattr(cfg, f))
    return result


def _resample(cfg: PipelineConfig, ds: dict[str, str]) -> PipelineConfig:
    expr_map: dict[str, object] = {}
    for f in PipelineConfig.DIST_FIELDS:
        raw = ds[f]
        expr_map[f] = raw if "(" in raw else (float(raw) if _is_float(raw) else raw)
    graph = DistGraph(expr_map, seed=cfg.seed)
    data = cfg.model_dump()
    for f in PipelineConfig.DIST_FIELDS:
        data[f] = graph.resolve_all()[f]
    new_cfg = PipelineConfig(**data)
    new_cfg._dist_expressions.update(
        {f: (v if isinstance(v, str) and "(" in v else None) for f, v in ds.items()}
    )
    return new_cfg


def _is_float(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


# ── section: Config ─────────────────────────────────────────────────

def _section_config() -> None:
    with st.expander("📂 Configuration", expanded=True):
        _file_loader()
        st.divider()
        _seed()
        st.divider()
        st.caption("📐 Track Parameters")
        _dist_field("track_length_m", "track_length_m")
        _dist_field("wall_thickness_m", "wall_thickness_m")
        _num_field("min_drivable_width_m", "min_drivable_width_m", 0.1, 0.1)
        st.divider()
        st.caption("⚙️ Optimizer Settings")
        _dist_field("friction_mu", "friction_mu")
        _dist_field("safety_margin_m", "safety_margin_m")
        _num_field("v_max_mps", "v_max_mps", 0.0, 1.0)
        st.divider()
        st.caption("📤 Export")
        _checkbox("export_occupancy_grid", "export_occupancy_grid")
        _checkbox("export_usd", "export_usd")
        st.divider()
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🔄 Resample", use_container_width=True):
                cfg = st.session_state[_K["config"]]
                st.session_state[_K["config"]] = _resample(
                    cfg, st.session_state[_K["dist_strings"]]
                )
                st.rerun()
        with c2:
            if st.button("💾 Export Config", use_container_width=True):
                _export_config_dialog()
        with c3:
            if st.button("⭐ Make Default", use_container_width=True):
                _make_default_dialog()


def _file_loader() -> None:
    uploaded = st.file_uploader("Upload YAML", type=["yaml", "yml"], key="fu")
    path_text = st.text_input("Or file path", key="fp")
    if st.button("Load", key="lb"):
        source = None
        if uploaded is not None:
            tmp = Path(f"/tmp/trackgen_{uploaded.name}")
            tmp.write_bytes(uploaded.getvalue())
            source = str(tmp)
        elif path_text.strip():
            source = path_text.strip()
        if source:
            try:
                cfg = load_config(config_file=source)
                st.session_state[_K["config"]] = cfg
                st.session_state[_K["dist_strings"]] = _extract_display(cfg)
                st.session_state[_K["loaded_file"]] = source
                _clear_downstream()
                st.success(f"Loaded: {source}")
            except (ValueError, FileNotFoundError) as e:
                st.error(str(e))


def _seed() -> None:
    cfg = st.session_state[_K["config"]]
    prev = st.session_state.get("sw", cfg.seed)
    seed = st.number_input(
        "🎲 Seed", value=cfg.seed, min_value=0, step=1,
        placeholder="Random", key="sw",
    )
    if seed != prev:
        cfg.seed = seed if seed != 0 else None
        if seed == 0:
            st.session_state.sw = None
        st.session_state[_K["config"]] = _resample(
            cfg, st.session_state[_K["dist_strings"]]
        )
        _clear_downstream()


def _dist_field(field: str, label: str) -> None:
    cfg = st.session_state[_K["config"]]
    cur = st.session_state[_K["dist_strings"]][field]
    sampled = getattr(cfg, field)
    c1, c2 = st.columns([3, 1])
    with c1:
        new = st.text_input(label, value=cur, key=f"d_{field}")
    with c2:
        st.metric("Sampled", f"{sampled:.3f}")
    if new != cur:
        if "(" in new:
            try:
                parse_dist(new)
            except (ParseError, UnknownDistributionError):
                st.warning(f"Invalid: `{new}`")
                return
        st.session_state[_K["dist_strings"]][field] = new
        st.session_state[_K["config"]] = _resample(
            cfg, st.session_state[_K["dist_strings"]]
        )
        _clear_downstream()


def _num_field(field: str, label: str, min_v: float, step: float) -> None:
    cfg = st.session_state[_K["config"]]
    new = st.number_input(
        label, value=float(getattr(cfg, field)),
        min_value=min_v, step=step, key=f"n_{field}",
    )
    if new != getattr(cfg, field):
        setattr(cfg, field, new)
        _clear_downstream()


def _checkbox(field: str, label: str) -> None:
    cfg = st.session_state[_K["config"]]
    new = st.checkbox(label, value=bool(getattr(cfg, field)), key=f"c_{field}")
    if new != getattr(cfg, field):
        setattr(cfg, field, new)


def _export_config_dialog() -> None:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    path = st.text_input(
        "Export path", value=f"config/pipeline/export-{ts}.yaml", key="exp_path",
    )
    if st.button("Confirm Export", key="ce"):
        try:
            result = export_config(st.session_state[_K["config"]], path)
            st.success(f"Exported → {result}")
        except OSError as e:
            st.error(str(e))


def _make_default_dialog() -> None:
    st.warning("Overwrite `config/pipeline/default.yaml`?")
    if st.button("Yes", key="cmd"):
        try:
            result = make_default(st.session_state[_K["config"]])
            st.success(f"Default updated → {result}")
            st.info("Backup: `default.yaml.bak`")
        except OSError as e:
            st.error(str(e))


# ── section: Geometry ───────────────────────────────────────────────

def _section_geometry() -> None:
    st.subheader("🛤️ Track Geometry")
    cfg = st.session_state[_K["config"]]

    c1, c2, c3 = st.columns(3)
    with c1:
        n_wp = st.number_input(
            "Waypoints", value=48, min_value=12, max_value=200,
            step=4, key="g_nwp",
        )
    with c2:
        pert = st.number_input(
            "Perturbation (m)", value=0.0, min_value=0.0,
            max_value=2.0, step=0.1, key="g_pert",
        )
    with c3:
        smooth = st.number_input(
            "Smoothing", value=50.0, min_value=0.0,
            max_value=200.0, step=5.0, key="g_smooth",
        )

    if st.button("⚡ Generate Track", type="primary", use_container_width=True):
        with st.spinner("Generating track geometry..."):
            try:
                gen = PolarGrowth(
                    num_waypoints=int(n_wp), perturbation_m=pert,
                    smoothing=smooth,
                )
                geom = generate_track(cfg, centerline_gen=gen, max_attempts=200)
                st.session_state[_K["geometry"]] = geom
                _clear_downstream(skip="geometry")
            except RuntimeError:
                st.error(
                    f"Failed to generate a valid track in 200 attempts.\\n\\n"
                    f"Track length: {cfg.track_length_m:.1f} m  |  "
                    f"Min width: {cfg.min_drivable_width_m:.1f} m\\n\\n"
                    f"Try: shorter track length, wider min width, "
                    f"or reduce perturbation."
                )

    geom = st.session_state.get(_K["geometry"])
    if geom is not None:
        _plot_track(geom)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("📥 Export CSVs", use_container_width=True):
                out = Path("output/streamlit_run")
                export_track(geom, cfg, out)
                st.success(f"CSVs → {out.resolve()}")
                for f in sorted(out.iterdir()):
                    if f.suffix == ".csv":
                        st.download_button(
                            f"⬇ {f.name}", f.read_bytes(), f.name,
                            key=f"dl_{f.name}",
                        )
        with c2:
            if st.button("⚙️ Generate INI", use_container_width=True):
                out = Path("output/streamlit_run")
                out.mkdir(parents=True, exist_ok=True)
                ini_path = generate_ini(cfg, out)
                st.session_state[_K["ini_path"]] = ini_path
                st.success(f"INI → {ini_path}")


def _plot_track(geom: TrackGeometry) -> None:
    fig, ax = plt.subplots(figsize=(10, 14))
    ax.fill(
        geom.outer_boundary[:, 0], geom.outer_boundary[:, 1],
        facecolor="lightgray", edgecolor="gray", lw=0.8, alpha=0.3,
    )
    ax.fill(
        geom.inner_boundary[:, 0], geom.inner_boundary[:, 1],
        facecolor="white", edgecolor="gray", lw=0.8,
    )
    ax.plot(
        geom.centerline[:, 0], geom.centerline[:, 1],
        "b-", lw=1.5, label="Centerline",
    )
    ax.plot(geom.centerline[0, 0], geom.centerline[0, 1], "go", ms=8, label="Start")
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title(
        f"Track — {geom.centerline.shape[0]} pts, "
        f"{(geom.w_tr_right + geom.w_tr_left).min():.2f} m min width"
    )
    ax.legend(loc="upper right")
    ax.grid(True, alpha=0.3)
    st.pyplot(fig)
    plt.close(fig)


# ── section: Raceline ───────────────────────────────────────────────

def _section_raceline() -> None:
    st.subheader("🏁 Raceline Optimization")
    geom = st.session_state.get(_K["geometry"])
    ini_path = st.session_state.get(_K["ini_path"])

    if geom is None:
        st.caption("Generate track geometry first ↑")
        return
    if ini_path is None:
        st.caption("Generate INI first ↑")
        return

    if st.button("🚀 Run Optimizer", type="primary", use_container_width=True):
        with st.spinner("Running IPOPT solver (3–6 minutes)..."):
            try:
                out = Path("output/streamlit_run")
                out.mkdir(parents=True, exist_ok=True)
                export_track(geom, st.session_state[_K["config"]], out)
                result = run_raceline(
                    out / "track-centerline.csv", ini_path, out,
                )
                opt_cl = np.loadtxt(result, delimiter=",")
                st.session_state[_K["raceline_csv"]] = str(result)
                st.session_state[_K["opt_centerline"]] = opt_cl
                st.success("Optimization converged!")
            except Exception as e:
                st.error(f"Optimizer failed: {e}")

    opt_cl = st.session_state.get(_K["opt_centerline"])
    if opt_cl is not None:
        _plot_raceline(geom, opt_cl)
        _plot_raceline_profiles()


def _plot_raceline(geom: TrackGeometry, opt_cl: np.ndarray) -> None:
    fig, ax = plt.subplots(figsize=(10, 14))
    ax.fill(
        geom.outer_boundary[:, 0], geom.outer_boundary[:, 1],
        facecolor="lightgray", edgecolor="gray", lw=0.5, alpha=0.2,
    )
    ax.fill(
        geom.inner_boundary[:, 0], geom.inner_boundary[:, 1],
        facecolor="white", edgecolor="gray", lw=0.5,
    )
    ax.plot(
        geom.centerline[:, 0], geom.centerline[:, 1],
        "b-", lw=1.0, alpha=0.4, label="Reference",
    )
    ax.plot(
        opt_cl[:, 0], opt_cl[:, 1],
        "r-", lw=2.0, label="Optimized Racing Line",
    )
    ax.plot(opt_cl[0, 0], opt_cl[0, 1], "go", ms=8, label="Start")
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title("Reference vs Optimized Racing Line")
    ax.legend()
    ax.grid(True, alpha=0.3)
    st.pyplot(fig)
    plt.close(fig)


def _plot_raceline_profiles() -> None:
    full_csv = Path("output/streamlit_run/track-raceline-full.csv")
    if not full_csv.is_file():
        return
    full = np.loadtxt(full_csv, delimiter=",")
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    axes[0, 0].plot(full[:, 0], full[:, 5], "b-", lw=1.2)
    axes[0, 0].set_xlabel("s [m]")
    axes[0, 0].set_ylabel("v [m/s]")
    axes[0, 0].set_title("Velocity")
    axes[0, 0].grid(alpha=0.3)
    axes[0, 1].plot(full[:, 0], full[:, 4], "r-", lw=1.2)
    axes[0, 1].set_xlabel("s [m]")
    axes[0, 1].set_ylabel("κ [rad/m]")
    axes[0, 1].set_title("Curvature")
    axes[0, 1].grid(alpha=0.3)
    axes[1, 0].plot(full[:, 0], full[:, 6], "g-", lw=1.2)
    axes[1, 0].set_xlabel("s [m]")
    axes[1, 0].set_ylabel("a_x [m/s²]")
    axes[1, 0].set_title("Longitudinal Accel")
    axes[1, 0].grid(alpha=0.3)
    axes[1, 1].plot(full[:, 0], full[:, 3], "m-", lw=1.2)
    axes[1, 1].set_xlabel("s [m]")
    axes[1, 1].set_ylabel("ψ [rad]")
    axes[1, 1].set_title("Heading")
    axes[1, 1].grid(alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    lap_m = full[-1, 0]
    v_avg = float(np.mean(full[:, 5]))
    v_max = float(np.max(full[:, 5]))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Lap Length", f"{lap_m:.1f} m")
    c2.metric("Avg Speed", f"{v_avg:.1f} m/s")
    c3.metric("Max Speed", f"{v_max:.1f} m/s")
    c4.metric("Est. Laptime", f"{lap_m / v_avg:.2f} s")


# ── helpers ─────────────────────────────────────────────────────────

def _clear_downstream(skip: str = "") -> None:
    """Clear geometry/INI/raceline when upstream config changes."""
    keys = [_K["geometry"], _K["ini_path"], _K["raceline_csv"], _K["opt_centerline"]]
    for k in keys:
        if k != skip and k in st.session_state:
            del st.session_state[k]


# ── main ────────────────────────────────────────────────────────────

def main() -> None:
    st.set_page_config(
        page_title="Roboracer Track Generator", page_icon="🏎️", layout="wide",
    )
    st.title("🏎️  Roboracer Track Generator")
    _init()

    _section_config()
    st.divider()
    _section_geometry()
    st.divider()
    _section_raceline()


if __name__ == "__main__":
    main()
