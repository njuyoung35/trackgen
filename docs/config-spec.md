# Config System Specification

## 1. Configuration Sources (Priority Order)

| Priority | Source | Scope | When Applied |
|----------|--------|-------|--------------|
| 1 (highest) | **CLI arguments** | Single run | Runtime |
| 2 | **Config file (via `--config` or UI load)** | Single run or session | Loaded on demand |
| 3 | **`config/pipeline/default.yaml`** | Project defaults | Always applied first |

### Key Principle
- **Streamlit UI sliders** affect only the **current app instance** — they are NOT saved to any config file automatically.
- **Export button** writes the current UI state to a **new YAML file** (user chooses path/filename).
- **"Make Default"** button overwrites **`config/pipeline/default.yaml`** with current UI state.

---

## 2. Configuration Files (with `distparser`)

### `config/pipeline/default.yaml`
```yaml
# Deterministic settings
seed: null                    # null = random; integer = deterministic
min_drivable_width_m: 1.5

# Probabilistic parameters (as strings)
track_length_m: "uniform(60, 90)"              # min=60, max=90
wall_thickness_m: "norm(loc=0.25, scale=0.025)"  # mean=0.25, std=0.025

# Optimizer settings (mapped to f110.ini)
friction_mu: "norm(loc=0.9, scale=0.05)"       # mean=0.9, std=0.05
safety_margin_m: "uniform(0.8, 1.0)"
v_max_mps: 15.0               # deterministic (not a distribution)

# Export options
export_occupancy_grid: true
export_usd: false
```

### `config/optimizer/mapping.yaml` (INI Mapping)
```yaml
# Maps config keys → f110.ini sections + keys
vehicle:
  mass_kg: "GENERAL_OPTIONS.veh_params.mass"
  width_m: "GENERAL_OPTIONS.veh_params.width"
  v_max_mps: "GENERAL_OPTIONS.veh_params.v_max"
  friction_mu: "OPTIMIZATION_OPTIONS.optim_opts_mintime.mue"
  safety_margin_m: "OPTIMIZATION_OPTIONS.optim_opts_mintime.width_opt"
```

### User‑Exported Config Files (e.g., `config/pipeline/experiment-01.yaml`)
```yaml
# Same schema as default.yaml, but with specific values
seed: 42
track_length_m: "uniform(70, 100)"
friction_mu: 0.95             # deterministic override
```

---

## 3. Config Loader Logic (with Distribution Parsing)

```python
import yaml
from distparser import parse_dist
from typing import Any, Union

def resolve_value(value: Any, seed: int = None) -> Any:
    """Parse string if it's a distribution, else return value."""
    if isinstance(value, str) and any(char in value for char in "()"):
        # Treat as potential distribution string
        try:
            dist = parse_dist(value)
            if seed is not None:
                dist.random_state = seed  # set seed for reproducibility
            return dist.rvs()
        except ValueError:
            # Not a valid distribution, return as-is
            return value
    return value

def load_config(cli_args=None, streamlit_ui_state=None):
    config = {}
    
    # 1. Project defaults (always loaded first)
    config.update(load_yaml("config/pipeline/default.yaml"))
    
    # 2. Config file passed via CLI or UI "Load Config"
    if cli_args.get("config_file"):
        config.update(load_yaml(cli_args["config_file"]))
    elif streamlit_ui_state.get("loaded_config_file"):
        config.update(load_yaml(streamlit_ui_state["loaded_config_file"]))
    
    # 3. CLI arguments (highest priority)
    if cli_args:
        config.update(cli_args)  # only keys present as flags
    
    # 4. Resolve distributions (after all overrides)
    seed = config.get("seed")
    for key, value in config.items():
        if key not in ["seed", "export_occupancy_grid", "export_usd"]:  # skip non-distribution keys
            config[key] = resolve_value(value, seed)
    
    return config
```

**Note:** Streamlit UI sliders are **not** passed to `load_config()` — they only modify the in‑memory state of the app instance.

---

## 4. Streamlit Integration

### Export Button
- **Function**: Exports current UI config to a YAML file.
- **Behavior**: 
  - User specifies filename (default: `config/pipeline/export-<timestamp>.yaml`).
  - Saves **all current UI values** (including any loaded config + slider adjustments).
  - Saves **distribution strings** (not sampled values) for probabilistic parameters.
- **File name**: User‑defined, but default path is `config/pipeline/`.

### "Make Default" Button
- **Function**: Overwrites **`config/pipeline/default.yaml`** with current UI config.
- **Behavior**: 
  - **Completely replaces** the existing default file (not a merge).
  - Creates a backup (`default.yaml.bak`) before overwriting.
  - Shows confirmation dialog before applying.
- **Effect**: All future runs (CLI or Streamlit) will use these new defaults.

### UI Behavior for Distributions
- **Display**: Show the **parsed distribution string** in a text field (e.g., `"norm(loc=0.25, scale=0.025)"`).
- **Editing**: User can modify the string directly (e.g., change `scale`).
- **Sampling**: Each UI interaction (slider, text edit) triggers a new **random sample** from the distribution, updating the preview.
- **Export**: Saves the **string representation** (not the sampled value) to the YAML file.

### Use Case Flow
1. User opens Streamlit app → loads `config/pipeline/default.yaml`.
2. User tweaks distribution strings or sliders → live preview updates (in‑memory only).
3. User clicks **"Export Config"** → saves current settings to `config/pipeline/experiment-01.yaml`.
4. User clicks **"Make Default"** → overwrites `config/pipeline/default.yaml` with current settings.
5. Later, user runs CLI → `--config config/pipeline/experiment-01.yaml` → uses exported settings.

---

## 5. Validation & Error Handling

### Schema Validation
- Use **Pydantic** to define config schema (types, ranges, required fields).
- Validate on:
  - Load (YAML → Python dict)
  - Before passing to generator/optimizer (catch invalid values early)

### Error Priorities
| Error Type | Handling |
|------------|----------|
| Invalid YAML syntax | Raise clear error with file path + line number |
| Invalid distribution string | Raise clear error: `"Invalid distribution: {string}"` |
| Distribution missing from registry | Suggest available distributions or allow custom registration |
| Missing required key | Fall back to default value if available; else raise |
| Value out of bounds (after sampling) | Clamp to min/max (with warning) |
| Incompatible type (e.g., distribution for boolean) | Raise type error during validation |
| Mapping key not found in INI | Log warning, skip override |

### Pydantic Schema
```python
from pydantic import BaseModel, validator
from typing import Optional, Union

class PipelineConfig(BaseModel):
    seed: Optional[int] = None
    track_length_m: Union[str, float] = "uniform(60, 90)"
    wall_thickness_m: Union[str, float] = "norm(loc=0.25, scale=0.025)"
    friction_mu: Union[str, float] = "norm(loc=0.9, scale=0.05)"
    safety_margin_m: Union[str, float] = "uniform(0.8, 1.0)"
    v_max_mps: float = 15.0
    min_drivable_width_m: float = 1.5
    export_occupancy_grid: bool = True
    export_usd: bool = False
    
    @validator('track_length_m', 'wall_thickness_m', 'friction_mu', 'safety_margin_m')
    def validate_distribution_string(cls, v):
        if isinstance(v, str) and any(char in v for char in "()"):
            try:
                parse_dist(v)  # test parse
            except ValueError as e:
                raise ValueError(f"Invalid distribution: {v}") from e
        return v
```

---

## 6. Folder Structure (Final)

```
config/
├── pipeline/
│   ├── default.yaml          # Project defaults (version‑controlled, overwritten by "Make Default")
│   ├── experiment-01.yaml    # User‑exported configs (may be version‑controlled)
│   └── ... (other exported configs)
├── vehicle/
│   └── f110.ini              # Full optimizer params (version‑controlled)
└── optimizer/
    └── mapping.yaml          # Config key → INI mapping (version‑controlled)

output/
└── track_<id>/
    ├── config-used.yaml      # Resolved config with SAMPLED VALUES (for reproducibility)
    ├── f110.ini              # Generated INI passed to optimizer
    └── ... (track files)
```

**Important:** `config-used.yaml` stores the **resolved (sampled) values**, not the distribution strings, so the exact numbers used are recorded.

---

## 7. CLI Usage Examples

```bash
# Use project defaults (samples distributions)
python src/main.py

# Deterministic run (override seed, sample distributions deterministically)
python src/main.py --seed 42

# Override a probabilistic parameter with a deterministic value
python src/main.py --wall_thickness_m 0.3

# Override with a different distribution
python src/main.py --track_length_m "uniform(70, 100)"

# Use a config file with distribution strings
python src/main.py --config config/pipeline/experiment-01.yaml

# Override friction only (with config file as base)
python src/main.py --config config/pipeline/experiment-01.yaml --friction_mu 0.85
```

---

## 8. Implementation Plan (Spec)

1. **Add `distparser` to dependencies** (`pyproject.toml`).
2. **Create config schema** with Pydantic, supporting `Union[str, float]` for probabilistic params.
3. **Implement loader** (`src/config/loader.py`) with priority logic and `resolve_value()` for parsing distributions.
4. **Implement saver** (`src/config/saver.py`) for export + "Make Default" (with backup), preserving string representations.
5. **Integrate with Streamlit**: UI shows strings, samples on interaction, exports strings, "Make Default" overwrites.
6. **Integrate with CLI**: Add `--config` flag and per‑key overrides (accept both deterministic values and distribution strings).
7. **Write tests**: Validate parsing, seeding, override priority, export, default overwrite.

---

## 9. Benefits of This Approach

| Benefit | Description |
|---------|-------------|
| **Reproducibility** | Seed controls all distributions deterministically |
| **Flexibility** | Users can switch between deterministic and probabilistic values easily |
| **Readability** | Config files are self‑documenting (e.g., `"norm(loc=0.25, scale=0.025)"`) |
| **Streamlit UX** | Live preview + export of exact distribution strings |
| **Single Source** | One library (`distparser`) handles all random generation |