"""Convex-hull centerline generator (§1.3 in research doc)."""

from __future__ import annotations

import numpy as np
from scipy.spatial import ConvexHull

from ._abc import CenterlineGenerator
from ._common import fit_periodic_spline, scale_to_length


class ConvexHullGenerator(CenterlineGenerator):
    """Convex hull + midpoint perturbation + spline fitting.

    Generates random points in the arena, computes their convex hull,
    displaces midpoints for organic shape, and fits a spline.

    Parameters:
        num_points: Random points placed in the arena.
        perturbation_m: Std-dev of midpoint displacement.
        smoothing: Spline smoothing factor (``splprep`` *s*).
        step_size_m: Output discretisation step length.
    """

    def __init__(
        self,
        num_points: int = 20,
        perturbation_m: float = 1.0,
        smoothing: float = 5.0,
        step_size_m: float = 0.25,
    ) -> None:
        self.num_points = num_points
        self.perturbation_m = perturbation_m
        self.smoothing = smoothing
        self.step_size_m = step_size_m

    def generate(
        self, target_length_m: float, rng: np.random.Generator
    ) -> np.ndarray:
        margin = 0.8
        arena_w = 8.0 - 2 * margin
        arena_h = 22.0 - 2 * margin

        # Random points in arena.
        pts_x = rng.uniform(margin, margin + arena_w, self.num_points)
        pts_y = rng.uniform(margin, margin + arena_h, self.num_points)
        pts = np.column_stack([pts_x, pts_y])

        # Convex hull.
        hull = ConvexHull(pts)
        hull_pts = pts[hull.vertices]

        # Displace midpoints.
        waypoints: list[tuple[float, float]] = []
        n_hull = len(hull_pts)
        for i in range(n_hull):
            waypoints.append((float(hull_pts[i, 0]), float(hull_pts[i, 1])))
            j = (i + 1) % n_hull
            mid = (hull_pts[i] + hull_pts[j]) / 2.0
            disp = rng.normal(0, self.perturbation_m, 2)
            mid += disp
            mid[0] = np.clip(mid[0], margin, margin + arena_w)
            mid[1] = np.clip(mid[1], margin, margin + arena_h)
            waypoints.append((float(mid[0]), float(mid[1])))

        waypoints_arr = np.array(waypoints)
        waypoints_arr = np.vstack([waypoints_arr, waypoints_arr[:1]])

        n_pts = max(int(target_length_m / self.step_size_m), 60)
        cl = fit_periodic_spline(waypoints_arr, n_pts, self.smoothing)
        return scale_to_length(cl, target_length_m)
