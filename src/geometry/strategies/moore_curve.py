"""Moore curve (closed Hilbert) waypoint preset."""

from __future__ import annotations

import numpy as np

from ._abc import CenterlineGenerator
from ._common import fit_periodic_spline, scale_to_length


class MooreCurveGenerator(CenterlineGenerator):
    """Space-filling Moore curve preset — closed-loop Hilbert variant.

    Generates waypoints along a Moore curve (order *n*) and maps them
    into the arena.  Order 3 produces 64 cells — ideal for 60–90 m tracks
    after spline fitting and scaling.

    Parameters:
        order: Moore curve order (2–4). 3 is recommended.
        perturbation_m: Std-dev of Gaussian jitter within each cell.
        smoothing: Spline smoothing factor.
        step_size_m: Output discretisation step.
    """

    def __init__(
        self,
        order: int = 3,
        perturbation_m: float = 0.15,
        smoothing: float = 10.0,
        step_size_m: float = 0.25,
    ) -> None:
        self.order = order
        self.perturbation_m = perturbation_m
        self.smoothing = smoothing
        self.step_size_m = step_size_m

    def generate(
        self, target_length_m: float, rng: np.random.Generator
    ) -> np.ndarray:
        margin = 0.8
        arena_w = 8.0 - 2 * margin  # 6.4
        arena_h = 22.0 - 2 * margin  # 20.4

        grid = 1 << self.order  # 2^order
        cell = arena_w / grid
        # Center the square grid vertically in the arena.
        y_offset = margin + (arena_h - grid * cell) / 2

        n_cells = 1 << (2 * self.order)  # 4^order
        pts: list[tuple[float, float]] = []
        for i in range(n_cells):
            gx, gy = _hilbert_xy(self.order, i)
            x = margin + gx * cell + cell / 2
            y = y_offset + gy * cell + cell / 2
            pts.append((x, y))
        pts.append(pts[0])

        waypoints = np.array(pts)

        if self.perturbation_m > 0:
            noise = rng.normal(0, self.perturbation_m, size=waypoints.shape)
            waypoints = waypoints + noise
            waypoints[:, 0] = np.clip(waypoints[:, 0], margin, margin + arena_w)
            waypoints[:, 1] = np.clip(waypoints[:, 1], y_offset, y_offset + grid * cell)

        n_pts = max(int(target_length_m / self.step_size_m), 60)
        cl = fit_periodic_spline(waypoints, n_pts, self.smoothing)
        return scale_to_length(cl, target_length_m)


def _hilbert_xy(order: int, idx: int) -> tuple[int, int]:
    """Map Hilbert curve index to (x, y) in [0, 2^order-1] grid."""
    x = y = 0
    n = 1
    for _s in range(order):
        rx = 1 & (idx // 2)
        ry = 1 & (idx ^ rx)
        x, y = _rot(n, x, y, rx, ry)
        x += n * rx
        y += n * ry
        idx //= 4
        n *= 2
    return x, y


def _rot(n: int, x: int, y: int, rx: int, ry: int) -> tuple[int, int]:
    """Rotate/flip a quadrant appropriately."""
    if ry == 0:
        if rx == 1:
            x = n - 1 - x
            y = n - 1 - y
        x, y = y, x
    return x, y
