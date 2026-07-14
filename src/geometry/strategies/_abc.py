"""Abstract interfaces for track geometry generators."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class CenterlineGenerator(ABC):
    """Generate a closed-loop 2D centerline."""

    @abstractmethod
    def generate(
        self, target_length_m: float, rng: np.random.Generator
    ) -> np.ndarray:
        """Return centerline as ``(N, 2)`` array — ``[x_m, y_m]``."""
        ...


class BoundaryGenerator(ABC):
    """Generate inner and outer track boundaries from a centerline."""

    @abstractmethod
    def generate(
        self,
        centerline: np.ndarray,
        drivable_width_m: float,
        wall_thickness_m: float,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Return ``(outer, inner, w_tr_right, w_tr_left)``."""
        ...
