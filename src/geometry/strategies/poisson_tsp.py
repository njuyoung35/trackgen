"""Poisson disk sampling + 2-opt TSP ordering waypoint preset."""

from __future__ import annotations

import numpy as np
from scipy.spatial.distance import cdist

from ._abc import CenterlineGenerator
from ._common import fit_periodic_spline, scale_to_length


class PoissonTSPGenerator(CenterlineGenerator):
    """Poisson disk sampling with 2-opt TSP ordering.

    Generates well-spaced random points in the arena via Poisson disk
    sampling, then orders them into a non-self-intersecting closed loop
    using greedy nearest-neighbor + 2-opt crossing removal.

    Parameters:
        radius_m: Minimum separation between points (1.5–3.0 m).
        perturbation_m: Additional Gaussian jitter.
        smoothing: Spline smoothing factor.
        step_size_m: Output discretisation step.
    """

    def __init__(
        self,
        radius_m: float = 2.0,
        perturbation_m: float = 0.2,
        smoothing: float = 5.0,
        step_size_m: float = 0.25,
    ) -> None:
        self.radius_m = radius_m
        self.perturbation_m = perturbation_m
        self.smoothing = smoothing
        self.step_size_m = step_size_m

    def generate(
        self, target_length_m: float, rng: np.random.Generator
    ) -> np.ndarray:
        margin = 0.8
        arena_w = 8.0 - 2 * margin
        arena_h = 22.0 - 2 * margin

        # Poisson disk sampling (bridson algorithm, simplified).
        points = _poisson_disk(
            margin, margin, margin + arena_w, margin + arena_h,
            self.radius_m, rng,
        )

        if len(points) < 4:
            # Fallback: random points.
            n_fallback = 12
            fx = rng.uniform(margin, margin + arena_w, n_fallback)
            fy = rng.uniform(margin, margin + arena_h, n_fallback)
            points = np.column_stack([fx, fy])

        # Greedy nearest-neighbor tour.
        dist = cdist(points, points)
        tour = _greedy_tour(dist)
        # 2-opt improvement.
        tour = _two_opt(tour, dist, max_iter=200)

        # Additional perturbation.
        if self.perturbation_m > 0:
            noise = rng.normal(0, self.perturbation_m, size=points.shape)
            points = points + noise
            points[:, 0] = np.clip(points[:, 0], margin, margin + arena_w)
            points[:, 1] = np.clip(points[:, 1], margin, margin + arena_h)

        waypoints = np.vstack([points[tour], points[tour[0]]])

        n_pts = max(int(target_length_m / self.step_size_m), 60)
        cl = fit_periodic_spline(waypoints, n_pts, self.smoothing)
        return scale_to_length(cl, target_length_m)


# ── internal helpers ────────────────────────────────────────────────

def _poisson_disk(
    x_min: float, y_min: float, x_max: float, y_max: float,
    r: float, rng: np.random.Generator, k: int = 30,
) -> np.ndarray:
    """Bridson's Poisson disk sampling. Returns (N, 2) array."""
    w = x_max - x_min
    h = y_max - y_min
    cell_size = r / np.sqrt(2)
    cols = max(1, int(w / cell_size) + 1)
    rows = max(1, int(h / cell_size) + 1)
    grid = np.full((rows, cols), -1, dtype=int)
    points: list[tuple[float, float]] = []

    # Seed point.
    sx = x_min + rng.uniform(0, w)
    sy = y_min + rng.uniform(0, h)
    points.append((sx, sy))
    active = [0]
    grid[int((sy - y_min) / cell_size), int((sx - x_min) / cell_size)] = 0

    while active:
        idx = active.pop(rng.integers(0, len(active)))
        px, py = points[idx]
        found = False
        for _ in range(k):
            angle = rng.uniform(0, 2 * np.pi)
            radius = rng.uniform(r, 2 * r)
            nx = px + radius * np.cos(angle)
            ny = py + radius * np.sin(angle)
            if nx < x_min or nx > x_max or ny < y_min or ny > y_max:
                continue
            gx = int((nx - x_min) / cell_size)
            gy = int((ny - y_min) / cell_size)
            ok = True
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    gx2, gy2 = gx + dx, gy + dy
                    if 0 <= gx2 < cols and 0 <= gy2 < rows:
                        nidx = grid[gy2, gx2]
                        if nidx >= 0:
                            qx, qy = points[nidx]
                            if (nx - qx) ** 2 + (ny - qy) ** 2 < r * r:
                                ok = False
                                break
                if not ok:
                    break
            if ok:
                new_idx = len(points)
                points.append((nx, ny))
                active.append(new_idx)
                grid[gy, gx] = new_idx
                found = True
                break
        if found:
            active.append(idx)  # re-add for another attempt

    return np.array(points)


def _greedy_tour(dist: np.ndarray) -> list[int]:
    """Greedy nearest-neighbor TSP tour."""
    n = len(dist)
    unvisited = set(range(1, n))
    tour = [0]
    while unvisited:
        last = tour[-1]
        nxt = min(unvisited, key=lambda j: dist[last, j])
        tour.append(nxt)
        unvisited.remove(nxt)
    return tour


def _two_opt(
    tour: list[int], dist: np.ndarray, max_iter: int = 200,
) -> list[int]:
    """2-opt improvement — remove edge crossings."""
    n = len(tour)
    improved = True
    iteration = 0
    while improved and iteration < max_iter:
        improved = False
        iteration += 1
        for i in range(n - 2):
            for j in range(i + 2, n - (0 if i > 0 else 1)):
                a, b = tour[i], tour[(i + 1) % n]
                c, d = tour[j], tour[(j + 1) % n]
                if dist[a, c] + dist[b, d] < dist[a, b] + dist[c, d]:
                    tour[i + 1 : j + 1] = reversed(tour[i + 1 : j + 1])
                    improved = True
    return tour
