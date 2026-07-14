"""Track geometry export — CSV files and metadata."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import yaml

from geometry.types import TrackGeometry
from config import PipelineConfig


def export_track(
    geom: TrackGeometry,
    config: PipelineConfig,
    output_dir: str | Path,
) -> Path:
    """Write track geometry files to *output_dir*.

    Creates:
    - ``track-centerline.csv`` — ``x_m, y_m, w_tr_right, w_tr_left``
    - ``track-outer-boundary.csv`` — ``x_m, y_m``
    - ``track-inner-boundary.csv`` — ``x_m, y_m``
    - ``track-metadata.yaml`` — seed, resolved params, timestamp

    Returns *output_dir* as a ``Path``.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    _write_csv(out / "track-centerline.csv",
               geom.centerline, geom.w_tr_right, geom.w_tr_left)
    _write_csv(out / "track-outer-boundary.csv", geom.outer_boundary)
    _write_csv(out / "track-inner-boundary.csv", geom.inner_boundary)
    _write_metadata(out / "track-metadata.yaml", geom, config)

    return out


# ── internal ────────────────────────────────────────────────────────

def _write_csv(path: Path, xy: np.ndarray, *extra: np.ndarray) -> None:
    """Write a no-header CSV with columns from *xy* and optional *extra*."""
    cols = [xy[:, 0], xy[:, 1]]
    for arr in extra:
        cols.append(arr)
    data = np.column_stack(cols)
    np.savetxt(path, data, delimiter=",", fmt="%.6f")


def _write_metadata(
    path: Path, geom: TrackGeometry, config: PipelineConfig,
) -> None:
    length_m = float(
        np.sum(np.linalg.norm(np.diff(geom.centerline, axis=0), axis=1))
    )
    bbox = geom.centerline
    meta: dict[str, object] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seed": config.seed,
        "track_length_m": round(length_m, 3),
        "min_drivable_width_m": config.min_drivable_width_m,
        "wall_thickness_m": config.wall_thickness_m,
        "v_max_mps": config.v_max_mps,
        "friction_mu": config.friction_mu,
        "safety_margin_m": config.safety_margin_m,
        "export_occupancy_grid": config.export_occupancy_grid,
        "export_usd": config.export_usd,
        "num_centerline_pts": len(geom.centerline),
        "bounding_box_m": {
            "x_min": round(float(bbox[:, 0].min()), 3),
            "x_max": round(float(bbox[:, 0].max()), 3),
            "y_min": round(float(bbox[:, 1].min()), 3),
            "y_max": round(float(bbox[:, 1].max()), 3),
        },
    }
    path.write_text(yaml.dump(meta, default_flow_style=False, sort_keys=False))
