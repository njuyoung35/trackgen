"""Stadium-shape centerline generator — rounded rectangle + spline + scale."""

from __future__ import annotations

import numpy as np

from ._abc import CenterlineGenerator
from ._common import fit_periodic_spline, scale_to_length


class StadiumGenerator(CenterlineGenerator):
    """Rounded-rectangle (stadium) base shape with spline fitting and scaling.

    Parameters:
        num_waypoints: Number of control points around the perimeter.
        perturbation_m: Std-dev of Gaussian jitter on waypoints.
        smoothing: Spline smoothing factor (``splprep`` *s*).
        step_size_m: Output discretisation step length.
    """

    def __init__(
        self,
        num_waypoints: int = 48,
        perturbation_m: float = 0.0,
        smoothing: float = 50.0,
        step_size_m: float = 0.25,
    ) -> None:
        self.num_waypoints = num_waypoints
        self.perturbation_m = perturbation_m
        self.smoothing = smoothing
        self.step_size_m = step_size_m

    def generate(
        self, target_length_m: float, rng: np.random.Generator
    ) -> np.ndarray:
        margin = 0.8

        w = rng.uniform(4.0, 6.0)
        max_h = 20.4 - w
        straight_h = rng.uniform(8.0, max_h)

        waypoints = _stadium_waypoints(w, straight_h, self.num_waypoints, margin)

        noise = rng.normal(0, self.perturbation_m, size=waypoints.shape)
        waypoints = waypoints + noise
        waypoints[:, 0] = np.clip(waypoints[:, 0], 0.0, 8.0)
        waypoints[:, 1] = np.clip(waypoints[:, 1], 0.0, 22.0)
        waypoints = np.vstack([waypoints, waypoints[:1]])

        n_pts = max(int(target_length_m / self.step_size_m), 60)
        cl = fit_periodic_spline(waypoints, n_pts, self.smoothing)
        return scale_to_length(cl, target_length_m)


def _stadium_waypoints(
    width: float, straight_h: float, n: int, margin: float,
) -> np.ndarray:
    """Generate *n* waypoints evenly around a vertical stadium."""
    cx = margin + width / 2.0
    r = width / 2.0
    bot_cy = margin + r
    top_cy = margin + r + straight_h
    pts: list[tuple[float, float]] = []

    rem = max(1, n // 4)
    for i in range(rem):
        frac = i / (rem - 1) if rem > 1 else 0.0
        pts.append((cx - r, bot_cy + frac * straight_h))
    rem = max(1, n // 4)
    for i in range(rem):
        a = np.pi - np.pi * i / (rem - 1) if rem > 1 else 0.0
        pts.append((cx + r * np.cos(a), top_cy + r * np.sin(a)))
    rem = max(1, n // 4)
    for i in range(rem):
        frac = i / (rem - 1) if rem > 1 else 0.0
        pts.append((cx + r, top_cy - frac * straight_h))
    rem = n - len(pts)
    for i in range(rem):
        a = 0.0 - np.pi * i / (rem - 1) if rem > 1 else 0.0
        pts.append((cx + r * np.cos(a), bot_cy + r * np.sin(a)))

    return np.array(pts[:n])
