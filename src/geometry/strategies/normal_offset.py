"""Normal-offset boundary generator (§2.2 in research doc)."""

from __future__ import annotations

import numpy as np

from ._abc import BoundaryGenerator
from ._common import half_widths


class NormalOffset(BoundaryGenerator):
    """Tangent/normal offset boundary generation with join styles.

    Computes outer/inner boundaries by offsetting each centerline point
    along its normal vector.  Self-intersections at tight corners are
    handled by a simple fillet (arc) join.

    Parameters:
        join_style: ``"round"`` (fillet arc) or ``"miter"`` (sharp corner).
    """

    def __init__(self, join_style: str = "round") -> None:
        self.join_style = join_style

    def generate(
        self,
        centerline: np.ndarray,
        drivable_width_m: float,
        wall_thickness_m: float,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        half_extent = drivable_width_m / 2.0 + wall_thickness_m

        # Compute tangents and normals at each point.
        tangents = np.roll(centerline, -1, axis=0) - np.roll(centerline, 1, axis=0)
        tangents[0] = centerline[1] - centerline[0]
        tangents[-1] = centerline[-1] - centerline[-2]
        norms = np.linalg.norm(tangents, axis=1, keepdims=True)
        norms[norms < 1e-9] = 1.0
        tangents = tangents / norms
        # Normal = rotate tangent 90° counter-clockwise.
        normals = np.column_stack([-tangents[:, 1], tangents[:, 0]])

        outer_pts = centerline + normals * half_extent
        inner_pts = centerline - normals * half_extent

        if self.join_style == "round":
            outer_pts = _fillet_corners(outer_pts, half_extent)
            inner_pts = _fillet_corners(inner_pts, half_extent)

        w_tr_right = half_widths(centerline, outer_pts, wall_thickness_m)
        w_tr_left = half_widths(centerline, inner_pts, wall_thickness_m)

        return outer_pts, inner_pts, w_tr_right, w_tr_left


def _fillet_corners(pts: np.ndarray, radius: float) -> np.ndarray:
    """Smooth sharp corners by inserting fillet arcs.

    When three consecutive points form a sharp angle, replace the
    middle point with a small arc of *radius*.
    """
    if len(pts) < 3:
        return pts
    result: list[np.ndarray] = [pts[0]]
    for i in range(1, len(pts) - 1):
        v1 = pts[i] - pts[i - 1]
        v2 = pts[i + 1] - pts[i]
        n1 = np.linalg.norm(v1)
        n2 = np.linalg.norm(v2)
        if n1 < 1e-9 or n2 < 1e-9:
            result.append(pts[i])
            continue
        v1u = v1 / n1
        v2u = v2 / n2
        cos_a = np.clip(np.dot(v1u, v2u), -1.0, 1.0)
        angle = np.arccos(cos_a)
        if angle < 0.2:  # shallow angle — keep the point
            result.append(pts[i])
        else:
            # Insert a small fillet arc.
            n_fillet = max(2, int(angle / 0.3))
            bisector = -(v1u + v2u)
            b_norm = np.linalg.norm(bisector)
            if b_norm > 1e-9:
                bisector = bisector / b_norm
            center = pts[i] + bisector * radius * 0.5
            start_dir = -v1u
            for j in range(1, n_fillet):
                a = -angle / 2 + angle * j / n_fillet
                ca, sa = np.cos(a), np.sin(a)
                rot = np.array([[ca, -sa], [sa, ca]])
                d = rot @ start_dir
                result.append(center + d * radius * 0.5)
    result.append(pts[-1])
    return np.array(result)
