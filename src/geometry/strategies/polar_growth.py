"""Angle-based polar growth centerline generator (§1.1 in research doc)."""

from __future__ import annotations

import numpy as np

from ._abc import CenterlineGenerator
from ._common import fit_periodic_spline, scale_to_length


class PolarGrowthGenerator(CenterlineGenerator):
    """Angle-based random walk with cubic Bezier closure and spline refinement.

    The agent walks from the origin with bounded heading changes,
    then closes the loop with a cubic Bezier curve matching C²
    continuity at both ends.

    Parameters:
        max_curvature: Maximum curvature in rad/m (controls turn sharpness).
        step_size_m: Discretisation step length in metres.
        smoothing: Spline smoothing factor (``splprep`` *s*).
    """

    def __init__(
        self,
        max_curvature: float = 2.0,
        step_size_m: float = 0.25,
        smoothing: float = 10.0,
    ) -> None:
        self.max_curvature = max_curvature
        self.step_size_m = step_size_m
        self.smoothing = smoothing

    def generate(
        self, target_length_m: float, rng: np.random.Generator
    ) -> np.ndarray:
        step = self.step_size_m
        kappa_max = self.max_curvature
        closure_ratio = 0.3

        # --- Walk phase (~70 % of target length) ---
        points: list[tuple[float, float]] = [(0.0, 0.0)]
        x, y, theta = 0.0, 0.0, 0.0
        cum_len = 0.0
        walk_target = target_length_m * (1.0 - closure_ratio)

        while cum_len < walk_target:
            dtheta = rng.uniform(-kappa_max * step, kappa_max * step)
            theta += dtheta
            x += step * np.cos(theta)
            y += step * np.sin(theta)
            points.append((x, y))
            cum_len += step

        # --- Cubic Bezier closure to origin ---
        p0 = np.array(points[-1])
        p3 = np.array([0.0, 0.0])
        t0 = np.array([np.cos(theta), np.sin(theta)])
        t3 = np.array([1.0, 0.0])
        chord = np.linalg.norm(p3 - p0)
        d = max(chord / 3.0, step)
        p1 = p0 + t0 * d
        p2 = p3 - t3 * d

        n_bezier = max(int(chord / step), 5)
        t_vals = np.linspace(0, 1, n_bezier)[:, np.newaxis]
        bezier = (
            (1 - t_vals) ** 3 * p0
            + 3 * (1 - t_vals) ** 2 * t_vals * p1
            + 3 * (1 - t_vals) * t_vals**2 * p2
            + t_vals**3 * p3
        )
        points.extend((float(b[0]), float(b[1])) for b in bezier[1:])

        path = np.array(points)
        # Remove exact duplicate consecutive points.
        keep = np.ones(len(path), dtype=bool)
        keep[1:] = np.any(np.diff(path, axis=0) != 0, axis=1)
        path = path[keep]

        if len(path) < 4:
            return path

        n_pts = max(int(target_length_m / step), 60)
        cl = fit_periodic_spline(path, n_pts, self.smoothing)
        return scale_to_length(cl, target_length_m)
