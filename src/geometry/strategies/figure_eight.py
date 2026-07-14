"""Figure-8 (lemniscate) parametric waypoint preset."""

from __future__ import annotations

import numpy as np

from ._abc import CenterlineGenerator
from ._common import fit_periodic_spline, scale_to_length


class FigureEightGenerator(CenterlineGenerator):
    """Parametric figure-8 (lemniscate) stretched to fit the arena.

    Parameters:
        amplitude: Half-width of the figure-8 (m).
        stretch: Vertical stretch factor (>1 = elongated).
        perturbation_m: Gaussian jitter on parametric coordinates.
        smoothing: Spline smoothing factor.
        step_size_m: Output discretisation step.
    """

    def __init__(
        self,
        amplitude: float = 3.5,
        stretch: float = 3.0,
        perturbation_m: float = 0.3,
        smoothing: float = 5.0,
        step_size_m: float = 0.25,
    ) -> None:
        self.amplitude = amplitude
        self.stretch = stretch
        self.perturbation_m = perturbation_m
        self.smoothing = smoothing
        self.step_size_m = step_size_m

    def generate(
        self, target_length_m: float, rng: np.random.Generator
    ) -> np.ndarray:
        n_raw = max(int(target_length_m / self.step_size_m), 80)
        t = np.linspace(0, 2 * np.pi, n_raw)
        x = self.amplitude * np.cos(t)
        y = self.amplitude * self.stretch * np.sin(t) * np.cos(t)

        if self.perturbation_m > 0:
            x += rng.normal(0, self.perturbation_m, n_raw)
            y += rng.normal(0, self.perturbation_m, n_raw)

        # Center in arena.
        x += 4.0
        y += 11.0

        waypoints = np.column_stack([x, y])

        n_pts = max(int(target_length_m / self.step_size_m), 60)
        cl = fit_periodic_spline(waypoints, n_pts, self.smoothing)
        return scale_to_length(cl, target_length_m)
