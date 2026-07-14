"""Shared helpers for geometry generators — splines, resampling, widths."""

from __future__ import annotations

import numpy as np
from scipy.interpolate import splev, splprep


def fit_periodic_spline(
    waypoints: np.ndarray, n_pts: int, smoothing: float,
) -> np.ndarray:
    """Fit a periodic cubic spline and return *n_pts* evenly-spaced points."""
    try:
        tck, _ = splprep(
            [waypoints[:, 0], waypoints[:, 1]],
            s=smoothing, per=1, k=3,
        )
        u = np.linspace(0, 1, n_pts)
        pts = np.column_stack(splev(u, tck))
    except Exception:
        pts = _resample_polyline(waypoints, n_pts)
    pts[-1] = pts[0]
    return pts


def scale_to_length(pts: np.ndarray, target_length_m: float) -> np.ndarray:
    """Uniformly scale *pts* about its centroid to *target_length_m*."""
    actual = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
    if actual > 0:
        ratio = target_length_m / actual
        centroid = pts.mean(axis=0)
        pts = (pts - centroid) * ratio + centroid
    pts[-1] = pts[0]
    return pts


def _resample_polyline(pts: np.ndarray, n: int) -> np.ndarray:
    """Resample a polyline to *n* evenly-spaced points."""
    t = np.zeros(len(pts))
    t[1:] = np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))
    t = t / t[-1] if t[-1] > 0 else t
    t_new = np.linspace(0, 1, n)
    return np.column_stack([
        np.interp(t_new, t, pts[:, 0]),
        np.interp(t_new, t, pts[:, 1]),
    ])


def half_widths(
    centerline: np.ndarray, boundary: np.ndarray, wall_thickness_m: float,
) -> np.ndarray:
    """Distance from each centerline point to nearest boundary point, minus wall."""
    if len(boundary) == 0:
        return np.zeros(len(centerline))
    diffs = centerline[:, np.newaxis, :] - boundary[np.newaxis, :, :]
    dists = np.linalg.norm(diffs, axis=2)
    return np.min(dists, axis=1) - wall_thickness_m


def arc_length(pts: np.ndarray) -> float:
    """Total chordal arc length of a polyline."""
    return float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
