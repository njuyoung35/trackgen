"""INI file generation — load base, apply config overrides via mapping."""

from __future__ import annotations

import json
from configparser import ConfigParser
from pathlib import Path
from typing import Any

import yaml

from config import PipelineConfig

# Paths relative to project root.
_BASE_INI = Path("config/vehicle/f110.ini")
_MAPPING_YAML = Path("config/optimizer/mapping.yaml")


def generate_ini(config: PipelineConfig, output_dir: str | Path) -> Path:
    """Generate ``f110.ini`` with config overrides applied.

    1. Load the base INI from ``config/vehicle/f110.ini``.
    2. Load the mapping from ``config/optimizer/mapping.yaml``.
    3. For each mapping entry present in *config*, inject the resolved
       value into the INI (overriding the base value).
    4. Write the result to ``*output_dir* / f110.ini``.

    Returns the path to the generated INI file.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    ini = _load_ini(_BASE_INI)
    mapping = _load_mapping(_MAPPING_YAML)

    for config_key, ini_path in mapping.items():
        if config_key not in config.model_fields:
            continue
        value = getattr(config, config_key, None)
        if value is None:
            continue
        section, key, sub_key = _parse_ini_path(ini_path)
        _set_json_subkey(ini, section, key, sub_key, value)

    ini_path = out / "f110.ini"
    with ini_path.open("w") as fh:
        ini.write(fh, space_around_delimiters=False)
    return ini_path


# ── internal ────────────────────────────────────────────────────────

def _load_ini(path: Path) -> ConfigParser:
    """Load an INI file, preserving case-sensitive keys."""
    cp = ConfigParser()
    cp.optionxform = str  # preserve case
    cp.read(path)
    return cp


def _load_mapping(path: Path) -> dict[str, str]:
    """Load the flat mapping ``{config_key: ini_path}`` from YAML.

    The YAML is structured as ``category: {key: ini_path, ...}``.
    We flatten it into a single dict.
    """
    raw = yaml.safe_load(path.read_text()) or {}
    flat: dict[str, str] = {}
    for _category, entries in raw.items():
        if isinstance(entries, dict):
            flat.update(entries)
    return flat


def _parse_ini_path(ini_path: str) -> tuple[str, str, str]:
    """Split ``SECTION.key.subkey`` into its three components."""
    parts = ini_path.split(".")
    if len(parts) != 3:
        raise ValueError(f"Invalid INI path: {ini_path!r}")
    return parts[0], parts[1], parts[2]


def _set_json_subkey(
    ini: ConfigParser, section: str, key: str, sub_key: str, value: Any,
) -> None:
    """Modify a JSON-embedded value inside an INI entry.

    The INI entry at ``[section].key`` is expected to contain a
    JSON object (dict).  We replace ``obj[sub_key]`` with *value*
    and write the modified JSON back.
    """
    raw = ini.get(section, key, fallback=None)
    if raw is None:
        return
    try:
        obj = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return
    if not isinstance(obj, dict):
        return
    obj[sub_key] = value
    ini.set(section, key, json.dumps(obj))
