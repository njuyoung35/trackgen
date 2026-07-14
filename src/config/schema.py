"""Pydantic models for pipeline configuration with distribution string validation."""

from typing import Any, ClassVar, Optional, Union

from distparser import ParseError, UnknownDistributionError, parse_dist
from pydantic import BaseModel, ConfigDict, PrivateAttr, field_validator


def _validate_distribution(v: Any) -> Any:
    """Validate that a distribution string is parseable by ``distparser``.

    Strings containing ``(`` are tested via :func:`parse_dist`.
    Non-strings and plain strings without parentheses pass through unchanged.

    Raises:
        ValueError: If the string looks like a distribution but fails to parse.
    """
    if isinstance(v, str) and "(" in v:
        try:
            parse_dist(v)
        except (ParseError, UnknownDistributionError) as e:
            raise ValueError(f"Invalid distribution: {v}") from e
    return v


class PipelineConfig(BaseModel):
    """Pipeline configuration with support for probabilistic parameters.

    Fields typed as ``Union[str, float]`` accept either a deterministic
    numeric value or a distparser expression string (e.g. ``"uniform(60, 90)"``).

    Bound keywords (``min=``, ``max=``, ``lbound=``, ``rbound=``) embedded in
    distribution strings are accepted by the validator and enforced by
    ``DistGraph`` at resolve time in the loader.
    """

    model_config = ConfigDict(extra="forbid")

    #: Field names that may contain distribution strings (shared with loader/saver).
    DIST_FIELDS: ClassVar[tuple[str, ...]] = (
        "track_length_m",
        "wall_thickness_m",
        "friction_mu",
        "safety_margin_m",
    )

    #: Original distribution expressions, populated by the loader before resolution.
    #: Keyed by field name; ``None`` means a deterministic value was supplied.
    _dist_expressions: dict[str, str | None] = PrivateAttr(default_factory=dict)

    seed: Optional[int] = None
    min_drivable_width_m: float = 1.5

    track_length_m: Union[str, float] = "uniform(60, 90)"
    wall_thickness_m: Union[str, float] = "norm(loc=0.25, scale=0.025)"
    friction_mu: Union[str, float] = "norm(loc=0.9, scale=0.05)"
    safety_margin_m: Union[str, float] = "uniform(0.8, 1.0)"

    v_max_mps: float = 15.0

    export_occupancy_grid: bool = True
    export_usd: bool = False

    @field_validator(
        "track_length_m",
        "wall_thickness_m",
        "friction_mu",
        "safety_margin_m",
        mode="before",
    )
    @classmethod
    def _check_distribution(cls, v: Any) -> Any:
        return _validate_distribution(v)

    @field_validator("min_drivable_width_m", "v_max_mps", mode="before")
    @classmethod
    def _check_positive(cls, v: Any) -> Any:
        """Ensure physical dimensions are strictly positive."""
        if isinstance(v, (int, float)) and v <= 0:
            raise ValueError(f"Must be > 0, got {v}")
        return v
