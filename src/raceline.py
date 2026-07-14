"""Raceline optimization bridge — subprocess wrapper and output parsing."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import numpy as np

_OPTIMIZER_DIR = Path("vendor/raceline-optimization")
_OPTIMIZER_SCRIPT = _OPTIMIZER_DIR / "main_globaltraj_f110.py"
_OPTIMIZER_INI = _OPTIMIZER_DIR / "params" / "f110.ini"


def run_raceline(
    track_csv: str | Path,
    ini_path: str | Path,
    output_dir: str | Path,
    *,
    map_name: str = "track",
    conda_env: str = "raceline",
) -> Path:
    """Run the vendored raceline optimizer and parse its output.

    The optimizer loads ``f110.ini`` from its own ``params/`` directory,
    so the generated INI is temporarily copied there before execution.

    Args:
        track_csv: Path to ``track-centerline.csv`` (columns: x_m, y_m,
                   w_tr_right, w_tr_left, no header).
        ini_path: Path to the generated ``f110.ini``.
        output_dir: Directory for output files.
        map_name: Name passed to the optimizer (arbitrary).
        conda_env: Name of the Conda environment with the optimizer
                   dependencies.

    Returns:
        Path to the extracted optimized centerline CSV
        (``track-optimized-centerline.csv``) — columns ``x_m, y_m``,
        no header.

    Raises:
        subprocess.CalledProcessError: If the optimizer exits non-zero.
        FileNotFoundError: If ``conda`` is not on ``PATH``.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    track_csv = Path(track_csv)
    ini_path = Path(ini_path)
    raw_output = out / "track-raceline-full.csv"

    # The optimizer reads f110.ini from its own params/ directory.
    # Back up the original, inject our generated INI, run, restore.
    backup = _OPTIMIZER_INI.with_suffix(".ini.bak")
    try:
        if _OPTIMIZER_INI.is_file():
            shutil.copy2(_OPTIMIZER_INI, backup)
        shutil.copy2(ini_path, _OPTIMIZER_INI)

        env = {**os.environ, "MPLBACKEND": "Agg"}
        cmd = [
            "conda", "run", "--no-capture-output",
            "-n", conda_env,
            "python3",
            str(_OPTIMIZER_SCRIPT),
            "--map_name", map_name,
            "--map_path", str(track_csv),
            "--export_path", str(raw_output),
        ]
        subprocess.run(cmd, check=True, cwd=Path.cwd(), env=env)
    finally:
        if backup.is_file():
            shutil.move(str(backup), str(_OPTIMIZER_INI))

    return _extract_optimized_centerline(raw_output, out)


# ── internal ────────────────────────────────────────────────────────

def _extract_optimized_centerline(raw_csv: Path, output_dir: Path) -> Path:
    """Parse the 7-column optimizer output and extract x_m, y_m."""
    if not raw_csv.is_file():
        raise FileNotFoundError(f"Optimizer did not produce output: {raw_csv}")

    data = np.loadtxt(raw_csv, delimiter=",", skiprows=0)

    if data.ndim != 2 or data.shape[1] < 3:
        raise ValueError(
            f"Expected optimizer output with ≥3 columns, got shape {data.shape}"
        )

    # Columns: s_m, x_m, y_m, psi_rad, kappa_radpm, vx_mps, ax_mps2
    optimized = data[:, 1:3]  # x_m, y_m

    out_path = output_dir / "track-optimized-centerline.csv"
    np.savetxt(out_path, optimized, delimiter=",", fmt="%.6f")
    return out_path
