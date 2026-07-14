"""Track geometry generators — one algorithm per module.

Public API:
- ``CenterlineGenerator`` / ``BoundaryGenerator`` — ABCs
- ``StadiumGenerator`` — rounded-rectangle + spline + scale
- ``PolarGrowthGenerator`` — angle-based walk + Bezier closure
- ``ConvexHullGenerator`` — convex hull + midpoint perturbation
- ``MooreCurveGenerator`` — closed-loop Hilbert variant
- ``HexSnakeGenerator`` — hexagonal grid snake ordering
- ``PoissonTSPGenerator`` — Poisson disk + 2-opt TSP
- ``FigureEightGenerator`` — lemniscate parametric curve
- ``CloverleafGenerator`` — four-lobed rose curve
- ``BufferOffset`` — Shapely buffer boundaries
- ``NormalOffset`` — tangent/normal offset with join styles

Legacy alias: ``PolarGrowth`` → ``StadiumGenerator``
"""

from ._abc import BoundaryGenerator, CenterlineGenerator
from .buffer_offset import BufferOffset
from .cloverleaf import CloverleafGenerator
from .convex_hull import ConvexHullGenerator
from .figure_eight import FigureEightGenerator
from .hex_snake import HexSnakeGenerator
from .moore_curve import MooreCurveGenerator
from .normal_offset import NormalOffset
from .poisson_tsp import PoissonTSPGenerator
from .polar_growth import PolarGrowthGenerator
from .stadium import StadiumGenerator

PolarGrowth = StadiumGenerator

__all__ = [
    "BoundaryGenerator",
    "BufferOffset",
    "CenterlineGenerator",
    "CloverleafGenerator",
    "ConvexHullGenerator",
    "FigureEightGenerator",
    "HexSnakeGenerator",
    "MooreCurveGenerator",
    "NormalOffset",
    "PoissonTSPGenerator",
    "PolarGrowth",
    "PolarGrowthGenerator",
    "StadiumGenerator",
]
