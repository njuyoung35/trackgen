"""Track generation pipeline — validation + rejection-sampling orchestration."""

from __future__ import annotations

import numpy as np
from numpy.random import Generator, default_rng
from shapely.geometry import LineString

from config import PipelineConfig
from geometry.strategies import (
    BufferOffset,
    CenterlineGenerator,
    PolarGrowth,
    BoundaryGenerator,
)
from geometry.types import TrackGeometry

# Roboracer arena dimensions (m) — with small overshoot tolerance for scaling.
_ARENA_WIDTH = 10.0
_ARENA_LENGTH = 26.0


def generate_track(
    config: PipelineConfig,
    *,
    centerline_gen: CenterlineGenerator | None = None,
    boundary_gen: BoundaryGenerator | None = None,
    max_attempts: int = 50,
) -> TrackGeometry:
    """Generate a validated track from pipeline configuration.

    Uses rejection sampling: generates centerlines until one passes
    all validation checks, then computes boundaries.

    Args:
        config: Resolved pipeline configuration.
        centerline_gen: Centerline generation strategy (default: ``PolarGrowth()``).
        boundary_gen: Boundary generation strategy (default: ``BufferOffset()``).
        max_attempts: Maximum generation attempts before raising.

    Returns:
        A validated ``TrackGeometry``.

    Raises:
        RuntimeError: If no valid centerline is generated within *max_attempts*.
    """
    rng = _make_rng(config.seed)
    target_length = float(config.track_length_m)
    min_width = float(config.min_drivable_width_m)
    wall = float(config.wall_thickness_m)

    if centerline_gen is None:
        centerline_gen = PolarGrowth()
    if boundary_gen is None:
        boundary_gen = BufferOffset()

    for attempt in range(1, max_attempts + 1):
        # Generate.
        cl = centerline_gen.generate(target_length, rng)

        # Validate centerline.
        errors = _validate_centerline(cl, target_length)
        if errors:
            continue  # reject, re-sample

        # Generate boundaries.
        outer, inner, w_right, w_left = boundary_gen.generate(cl, min_width, wall)

        # Validate boundaries.
        errors = _validate_boundaries(inner, min_width)
        if errors:
            continue  # reject, re-sample

        return TrackGeometry(
            centerline=cl,
            outer_boundary=outer,
            inner_boundary=inner,
            w_tr_right=w_right,
            w_tr_left=w_left,
        )

    raise RuntimeError(
        f"Failed to generate a valid track in {max_attempts} attempts"
    )


# ── internal helpers ────────────────────────────────────────────────

_ARENA_BBOX = (-_ARENA_WIDTH / 2, -_ARENA_LENGTH / 2, _ARENA_WIDTH / 2, _ARENA_LENGTH / 2)


def _make_rng(seed: int | None) -> Generator:
    if seed is not None:
        return default_rng(seed)
    return default_rng()


def _validate_centerline(cl: np.ndarray, target_length: float) -> list[str]:
    """Return a list of failure reasons (empty = valid)."""
    failures: list[str] = []

    # Closed loop.
    if np.linalg.norm(cl[0] - cl[-1]) > 0.01:
        failures.append("not closed")

    # No self-intersection.
    if not LineString(cl).is_simple:
        failures.append("self-intersecting")

    # Length within tolerance (±2 %).
    actual = float(np.sum(np.linalg.norm(np.diff(cl, axis=0), axis=1)))
    if actual > 0 and abs(actual - target_length) / target_length > 0.02:
        failures.append(f"length {actual:.1f} vs target {target_length:.1f}")

    # Fits in arena (centered, axis-aligned bbox).
    centered = cl - cl.mean(axis=0)
    min_xy = centered.min(axis=0)
    max_xy = centered.max(axis=0)
    if (max_xy[0] - min_xy[0] > _ARENA_WIDTH or
        max_xy[1] - min_xy[1] > _ARENA_LENGTH):
        failures.append("outside arena")

    return failures


def _validate_boundaries(inner: np.ndarray, min_width: float) -> list[str]:
    """Return a list of failure reasons (empty = valid)."""
    failures: list[str] = []

    if len(inner) == 0:
        failures.append("inner boundary collapsed")
    else:
        # Quick sanity: inner area must be positive.
        inner_ls = LineString(inner)
        if not inner_ls.is_ring or inner_ls.is_empty:
            failures.append("inner boundary invalid")

    return failures
