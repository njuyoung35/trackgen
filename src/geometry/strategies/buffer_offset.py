"""Shapely buffer-based boundary generator."""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, MultiPolygon, Polygon

from ._abc import BoundaryGenerator
from ._common import half_widths


class BufferOffset(BoundaryGenerator):
    """Shapely buffer-based boundary generation.

    Computes outer/inner boundaries by offsetting the centerline polygon
    by ``±(drivable_width / 2 + wall_thickness)``.
    """

    def generate(
        self,
        centerline: np.ndarray,
        drivable_width_m: float,
        wall_thickness_m: float,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        half_extent = drivable_width_m / 2.0 + wall_thickness_m
        ls = LineString(centerline)

        poly = Polygon(ls) if ls.is_ring else Polygon(centerline)
        outer_geom = poly.buffer(half_extent)
        inner_geom = poly.buffer(-half_extent)

        outer_pts = np.array(_largest_poly(outer_geom).exterior.coords)
        inner_pts = (
            np.array(_largest_poly(inner_geom).exterior.coords)
            if not inner_geom.is_empty
            else np.zeros((0, 2))
        )

        w_tr_right = half_widths(centerline, outer_pts, wall_thickness_m)
        w_tr_left = half_widths(centerline, inner_pts, wall_thickness_m)

        return outer_pts, inner_pts, w_tr_right, w_tr_left


def _largest_poly(geom):
    """Return the largest Polygon from a Polygon or MultiPolygon."""
    if isinstance(geom, MultiPolygon):
        return max(geom.geoms, key=lambda p: p.area)
    return geom
