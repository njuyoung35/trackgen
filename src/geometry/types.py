"""Shared data types for track geometry."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class TrackGeometry:
    """Resolved track geometry ready for CSV export.

    Attributes:
        centerline: Centerline points as ``(N, 2)`` array — ``[x_m, y_m]``.
        outer_boundary: Outer wall boundary as ``(M, 2)`` array.
        inner_boundary: Inner wall boundary as ``(M, 2)`` array.
        w_tr_right: Right half-width at each centerline point, ``(N,)``.
        w_tr_left: Left half-width at each centerline point, ``(N,)``.
    """

    centerline: np.ndarray
    outer_boundary: np.ndarray
    inner_boundary: np.ndarray
    w_tr_right: np.ndarray
    w_tr_left: np.ndarray
