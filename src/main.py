"""Track generation pipeline entry point."""

from __future__ import annotations

import argparse

from config import load_config


def _dist_or_float(value: str) -> str | float:
    """Parse a CLI value: try ``float`` first, fall back to raw string.

    This lets ``--track_length_m 75.0`` produce a deterministic float
    while ``--track_length_m "uniform(70, 100)"`` stays a string for
    distribution resolution.
    """
    try:
        return float(value)
    except ValueError:
        return value


def _build_cli_args(args: argparse.Namespace) -> dict[str, object]:
    """Extract only explicitly-set overrides from parsed CLI args.

    Flags left at their ``None`` default were not passed and are excluded
    so they don't shadow config-file or default values.
    """
    overrides: dict[str, object] = {}
    for key, value in vars(args).items():
        if key == "config":
            continue
        if value is not None:
            overrides[key] = value
    return overrides


def main(argv: list[str] | None = None) -> None:
    """Parse CLI arguments and print the resolved pipeline configuration."""
    parser = argparse.ArgumentParser(
        prog="trackgen",
        description="Roboracer track generation pipeline.",
    )

    # -- File source
    parser.add_argument(
        "--config", type=str, default=None, metavar="FILE",
        help="Path to a YAML config file",
    )

    # -- Deterministic overrides
    parser.add_argument("--seed", type=int, default=None,
                        help="RNG seed (omit for random)")
    parser.add_argument("--min_drivable_width_m", type=float, default=None,
                        metavar="M")
    parser.add_argument("--v_max_mps", type=float, default=None,
                        metavar="MPS")

    # -- Distribution-capable overrides (float or dist string)
    parser.add_argument("--track_length_m", type=_dist_or_float, default=None,
                        metavar="VAL")
    parser.add_argument("--wall_thickness_m", type=_dist_or_float, default=None,
                        metavar="VAL")
    parser.add_argument("--friction_mu", type=_dist_or_float, default=None,
                        metavar="VAL")
    parser.add_argument("--safety_margin_m", type=_dist_or_float, default=None,
                        metavar="VAL")

    # -- Boolean toggles
    parser.add_argument("--export_occupancy_grid",
                        action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--export_usd",
                        action=argparse.BooleanOptionalAction, default=None)

    args = parser.parse_args(argv)

    try:
        config = load_config(
            cli_args=_build_cli_args(args),
            config_file=args.config,
        )
    except (ValueError, FileNotFoundError) as e:
        parser.error(str(e))

    print(config.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
