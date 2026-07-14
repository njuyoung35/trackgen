"""Hexagonal grid snake/spiral waypoint preset."""

from __future__ import annotations

import numpy as np

from ._abc import CenterlineGenerator
from ._common import fit_periodic_spline, scale_to_length


class HexSnakeGenerator(CenterlineGenerator):
    """Hexagonal lattice with snake (zigzag) ordering.

    Places points on a hexagonal grid, connects them in a snake pattern
    across the arena, and closes the loop.  Natural 60°/120° turn angles.

    Parameters:
        spacing_m: Center-to-center hex spacing (1.5–3.0 m).
        perturbation_m: Std-dev of Gaussian jitter within each cell.
        smoothing: Spline smoothing factor.
        step_size_m: Output discretisation step.
    """

    def __init__(
        self,
        spacing_m: float = 2.0,
        perturbation_m: float = 0.2,
        smoothing: float = 10.0,
        step_size_m: float = 0.25,
    ) -> None:
        self.spacing_m = spacing_m
        self.perturbation_m = perturbation_m
        self.smoothing = smoothing
        self.step_size_m = step_size_m

    def generate(
        self, target_length_m: float, rng: np.random.Generator
    ) -> np.ndarray:
        margin = 0.8
        arena_w = 8.0 - 2 * margin
        arena_h = 22.0 - 2 * margin

        d = self.spacing_m
        col_spacing = d * np.sqrt(3) / 2
        row_spacing = d

        n_cols = max(2, int((arena_w - d) / col_spacing) + 1)
        n_rows = max(2, int((arena_h - d) / row_spacing) + 1)

        # Offset to center the grid.
        x_off = margin + (arena_w - (n_cols - 1) * col_spacing) / 2
        y_off = margin + (arena_h - (n_rows - 1) * row_spacing) / 2

        waypoints: list[tuple[float, float]] = []
        for row in range(n_rows):
            cols = range(n_cols) if row % 2 == 0 else range(n_cols - 1, -1, -1)
            for col in cols:
                x = x_off + col * col_spacing
                y = y_off + row * row_spacing
                if col % 2 == 1:
                    y += row_spacing / 2
                waypoints.append((x, y))

        waypoints.append(waypoints[0])
        wp = np.array(waypoints)

        if self.perturbation_m > 0:
            noise = rng.normal(0, self.perturbation_m, size=wp.shape)
            wp = wp + noise
            wp[:, 0] = np.clip(wp[:, 0], margin, margin + arena_w)
            wp[:, 1] = np.clip(wp[:, 1], margin, margin + arena_h)

        n_pts = max(int(target_length_m / self.step_size_m), 60)
        cl = fit_periodic_spline(wp, n_pts, self.smoothing)
        return scale_to_length(cl, target_length_m)
