"""Track geometry generation — centerlines, boundaries, and validation.

Public API
----------
- ``TrackGeometry`` — dataclass holding generated geometry.
- ``generate_track`` — orchestrate generation with rejection-sampling.
- ``PolarGrowth`` — angle-based centerline generator.
- ``BufferOffset`` — Shapely buffer boundary generator.
- ``CenterlineGenerator`` — abstract interface for centerline generation.
- ``BoundaryGenerator`` — abstract interface for boundary generation.
"""

from geometry.pipeline import generate_track
from geometry.strategies import (
    BufferOffset,
    CenterlineGenerator,
    BoundaryGenerator,
    PolarGrowth,
)
from geometry.types import TrackGeometry

__all__ = [
    "BufferOffset",
    "BoundaryGenerator",
    "CenterlineGenerator",
    "PolarGrowth",
    "TrackGeometry",
    "generate_track",
]
